"""
Populate missing ImageFields from Wikimedia Commons / Wikipedia.

Equivalent to Admin → Choose File → Save, for records with no image.
Does not overwrite existing images.
"""
from __future__ import annotations

import io
import json
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from PIL import Image

from smarttour_app.models import Destination, TouristPlace, Hotel, Restaurant
from smarttour_app.image_utils import validate_tourism_image

USER_AGENT = (
    "SmartTour/1.0 (educational tourism project; image attribution via Wikimedia/Wikipedia)"
)
MAX_BYTES = 5 * 1024 * 1024
SLEEP = 0.35
ALLOWED_MIME = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


class Command(BaseCommand):
    help = "Download suitable images and assign them to records with empty ImageFields."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Search only; do not save files or update the database.",
        )

    def handle(self, *args, **options):
        self.dry_run = options["dry_run"]
        self.opener = urllib.request.build_opener()
        self.failures = []
        self.added = 0
        self.skipped = 0
        self.already = 0

        self._backup_db()

        jobs = self._collect_jobs()
        total = len(jobs)
        self.stdout.write(self.style.NOTICE(f"Missing-image jobs: {total}"))

        for i, job in enumerate(jobs, start=1):
            obj, kind, queries = job
            label = f"{kind}: {obj.name}"
            try:
                if self._has_image(obj):
                    self.already += 1
                    self.stdout.write(f"[{i}/{total}] {label} → already has image (skipped)")
                    continue
                url, mime = self._find_image(queries)
                if not url:
                    self.failures.append((label, "no suitable image found"))
                    self.stdout.write(self.style.WARNING(f"[{i}/{total}] {label} → FAILED (no image)"))
                    continue
                if self.dry_run:
                    self.stdout.write(f"[{i}/{total}] {label} → would download {url[:80]}...")
                    continue
                data, ext = self._download_and_validate(url, mime)
                filename = self._filename(kind, obj, ext)
                obj.image.save(filename, ContentFile(data), save=True)
                obj.refresh_from_db()
                if not obj.image:
                    raise RuntimeError("ImageField empty after save")
                self.added += 1
                self.stdout.write(self.style.SUCCESS(f"[{i}/{total}] {label} → downloading image... ✓"))
            except Exception as exc:
                self.failures.append((label, str(exc)))
                self.stdout.write(self.style.ERROR(f"[{i}/{total}] {label} → FAILED ({exc})"))
            time.sleep(SLEEP)

        self.stdout.write("")
        self.stdout.write(self.style.NOTICE("=== Summary ==="))
        self.stdout.write(f"Images successfully added: {self.added}")
        self.stdout.write(f"Already had images (skipped overwrite): {self.already}")
        self.stdout.write(f"Failed: {len(self.failures)}")
        if self.failures:
            self.stdout.write(self.style.WARNING("Failures:"))
            for name, reason in self.failures:
                self.stdout.write(f"  - {name}: {reason}")

    def _backup_db(self):
        db_path = Path(settings.DATABASES["default"]["NAME"])
        if db_path.exists() and not self.dry_run:
            backup = db_path.with_suffix(".sqlite3.bak-before-images")
            if db_path.suffix == ".sqlite3":
                backup = db_path.parent / (db_path.stem + ".bak-before-images.sqlite3")
            shutil.copy2(db_path, backup)
            self.stdout.write(self.style.NOTICE(f"Database backup: {backup}"))

    def _has_image(self, obj):
        return bool(obj.image) and bool(getattr(obj.image, "name", ""))

    def _collect_jobs(self):
        jobs = []
        for dest in Destination.objects.all().order_by("id"):
            if self._has_image(dest):
                self.already += 1
                continue
            queries = [
                dest.name,
                f"{dest.name} {dest.state} India",
                f"{dest.name} India tourism",
            ]
            jobs.append((dest, "Destination", queries))

        for place in TouristPlace.objects.select_related("destination").all().order_by("id"):
            if self._has_image(place):
                self.already += 1
                continue
            dest_name = place.destination.name
            queries = [
                place.name,
                f"{place.name} {dest_name}",
                f"{place.name} {dest_name} India",
                f"{place.get_category_display()} {dest_name} India",
            ]
            jobs.append((place, "Attraction", queries))

        for hotel in Hotel.objects.select_related("destination").all().order_by("id"):
            if self._has_image(hotel):
                self.already += 1
                continue
            dest_name = hotel.destination.name
            queries = [
                hotel.name,
                f"{hotel.name} {dest_name}",
                f"{dest_name} palace hotel India",
                f"{dest_name} resort hotel India",
                f"{dest_name} hotel India",
            ]
            jobs.append((hotel, "Hotel", queries))

        for rest in Restaurant.objects.select_related("destination").all().order_by("id"):
            if self._has_image(rest):
                self.already += 1
                continue
            dest_name = rest.destination.name
            cuisine = (rest.cuisine or "Indian food").split(",")[0].strip()
            queries = [
                rest.name,
                f"{rest.name} {dest_name}",
                f"{cuisine} restaurant {dest_name} India",
                f"{cuisine} food India",
                f"{dest_name} cuisine India",
                "Indian restaurant food",
            ]
            jobs.append((rest, "Restaurant", queries))
        return jobs

    def _find_image(self, queries):
        seen = set()
        for q in queries:
            q = (q or "").strip()
            if not q or q.lower() in seen:
                continue
            seen.add(q.lower())
            found = self._wikipedia_image(q)
            if found:
                return found
            found = self._commons_image(q)
            if found:
                return found
        return None

    def _get_json(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with self.opener.open(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _wikipedia_image(self, title):
        encoded = urllib.parse.quote(title.replace(" ", "_"), safe="")
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
        try:
            data = self._get_json(url)
        except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError):
            return None
        if data.get("type") in ("disambiguation", "not_found"):
            return None
        for key in ("originalimage", "thumbnail"):
            img = data.get(key) or {}
            src = img.get("source")
            if src and not src.lower().endswith(".svg"):
                mime = "image/jpeg"
                if src.lower().endswith(".png"):
                    mime = "image/png"
                elif src.lower().endswith(".webp"):
                    mime = "image/webp"
                return src, mime
        return None

    def _commons_image(self, query):
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": f"{query} -filetype:draw -filetype:svg",
            "gsrnamespace": 6,
            "gsrlimit": "8",
            "prop": "imageinfo",
            "iiprop": "url|mime|size",
            "iiurlwidth": "1400",
        }
        url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
        try:
            data = self._get_json(url)
        except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError):
            return None
        pages = (data.get("query") or {}).get("pages") or {}
        for page in pages.values():
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            mime = (info.get("mime") or "").lower()
            if mime not in ALLOWED_MIME:
                continue
            size = info.get("size") or 0
            if size and size > MAX_BYTES:
                # try thumbnail
                thumb = info.get("thumburl")
                if thumb:
                    return thumb, mime
                continue
            file_url = info.get("thumburl") or info.get("url")
            if file_url:
                return file_url, mime
        return None

    def _download_and_validate(self, url, mime):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with self.opener.open(req, timeout=40) as resp:
            data = resp.read()
            content_type = (resp.headers.get("Content-Type") or mime or "").split(";")[0].strip().lower()
        if len(data) > MAX_BYTES:
            data = self._resize_jpeg(data)
        if len(data) > MAX_BYTES:
            raise ValueError("image still larger than 5 MB after resize")
        ext = ALLOWED_MIME.get(content_type) or ALLOWED_MIME.get(mime, ".jpg")
        # Validate with Pillow
        img = Image.open(io.BytesIO(data))
        img.verify()
        img = Image.open(io.BytesIO(data))
        if img.mode not in ("RGB", "RGBA", "L"):
            img = img.convert("RGB")
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=85)
            data = buf.getvalue()
            ext = ".jpg"
        fake = ContentFile(data, name=f"check{ext}")
        validate_tourism_image(fake)
        return data, ext

    def _resize_jpeg(self, data):
        img = Image.open(io.BytesIO(data))
        img = img.convert("RGB")
        img.thumbnail((1600, 1200))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=82, optimize=True)
        return buf.getvalue()

    def _filename(self, kind, obj, ext):
        dest = getattr(obj, "destination", None)
        dest_part = slugify(dest.name) if dest else slugify(getattr(obj, "state", ""))
        name = slugify(obj.name)[:50] or "image"
        return f"{name}-{dest_part}{ext}"
