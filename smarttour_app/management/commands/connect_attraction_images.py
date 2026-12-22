"""
Management command to connect existing images in media/places/img
with the corresponding TouristPlace / Attraction database records.
Ensures atomic execution, duplicate prevention, and zero modification to other fields.
"""
import os
import sys
import re

# Ensure project root is in sys.path when run directly
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smarttour.settings')
import django
django.setup()

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from smarttour_app.models import TouristPlace


def normalize(text):
    """Normalize string for robust matching across spaces, punctuation, case, and hyphens."""
    stem = os.path.splitext(text)[0]
    stem = re.sub(r'[\'\"’]', '', stem)
    stem = re.sub(r'[-_\s]+', ' ', stem)
    return stem.strip().lower()


class Command(BaseCommand):
    help = 'Connect existing images in media/places/img to corresponding TouristPlace records'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulate image connection without committing to the database',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        img_dir = os.path.join(settings.MEDIA_ROOT, 'places', 'img')

        if not os.path.exists(img_dir):
            raise CommandError(f"Directory not found: {img_dir}")

        image_files = sorted([
            f for f in os.listdir(img_dir)
            if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))
        ])

        self.stdout.write(f"Found {len(image_files)} image files in {img_dir}")

        # Fetch existing attractions
        all_places = list(TouristPlace.objects.select_related('destination').all())
        places_by_name = {p.name: p for p in all_places}
        places_by_norm = {normalize(p.name): p for p in all_places}
        places_by_slug = {p.slug: p for p in all_places}

        # Build and verify mapping: Image filename -> Attraction Name -> Attraction ID
        mappings = []
        unmatched_images = []
        seen_attraction_ids = set()

        for filename in image_files:
            stem, _ = os.path.splitext(filename)
            norm_name = normalize(filename)

            matched_place = None
            if stem in places_by_name:
                matched_place = places_by_name[stem]
            elif norm_name in places_by_norm:
                matched_place = places_by_norm[norm_name]
            elif norm_name.replace(' ', '-') in places_by_slug:
                matched_place = places_by_slug[norm_name.replace(' ', '-')]

            if matched_place:
                if matched_place.id in seen_attraction_ids:
                    self.stderr.write(
                        self.style.WARNING(f"Conflict: Attraction '{matched_place.name}' (ID: {matched_place.id}) matched multiple images!")
                    )
                seen_attraction_ids.add(matched_place.id)
                mappings.append({
                    'filename': filename,
                    'place': matched_place,
                    'rel_path': f"places/img/{filename}",
                })
            else:
                unmatched_images.append(filename)

        # Print mapping
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write("VERIFIED MAPPING: Image filename -> Existing Attraction Name -> Attraction ID")
        self.stdout.write("=" * 70)
        for idx, item in enumerate(mappings, start=1):
            p = item['place']
            self.stdout.write(
                f"{idx:2d}. {item['filename']} -> {p.name} (ID: {p.id}, Destination: {p.destination.name})"
            )
        self.stdout.write("=" * 70 + "\n")

        if unmatched_images:
            self.stderr.write(
                self.style.WARNING(f"Unmatched image files ({len(unmatched_images)}): {unmatched_images}")
            )

        updated_count = 0
        already_connected_count = 0

        try:
            with transaction.atomic():
                for item in mappings:
                    place = item['place']
                    target_rel_path = item['rel_path']

                    # Check if already connected
                    if place.image and place.image.name == target_rel_path:
                        already_connected_count += 1
                        continue

                    # Update only the image field
                    place.image = target_rel_path
                    place.save(update_fields=['image'])
                    updated_count += 1

                if dry_run:
                    self.stdout.write(self.style.NOTICE("Dry run requested - rolling back transaction."))
                    transaction.set_rollback(True)
                else:
                    self.stdout.write(self.style.SUCCESS("All image updates committed successfully."))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Error occurred during image update: {e}"))
            raise

        self.stdout.write("\n" + "=" * 50)
        self.stdout.write("SUMMARY")
        self.stdout.write("=" * 50)
        self.stdout.write(f"- Total image files: {len(image_files)}")
        self.stdout.write(f"- Matched images: {len(mappings)}")
        self.stdout.write(f"- Updated image fields: {updated_count}")
        self.stdout.write(f"- Already connected images: {already_connected_count}")
        self.stdout.write(f"- Unmatched images: {len(unmatched_images)}")
        self.stdout.write("=" * 50)


if __name__ == '__main__':
    from django.core.management import call_command
    call_command('connect_attraction_images', *sys.argv[1:])
