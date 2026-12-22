"""
Management command to import attractions (TouristPlace records) from a CSV file.
Ensures atomic execution, duplicate prevention, and exact field preservation.
"""
import os
import sys

# Ensure project root is in sys.path when run directly
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smarttour.settings')
import django
django.setup()

import csv
from decimal import Decimal
import datetime
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, models
from smarttour_app.models import Destination, TouristPlace


class Command(BaseCommand):
    help = 'Import attractions from CSV into TouristPlace table atomically without duplicates'

    def add_arguments(self, parser):
        parser.add_argument(
            '--csv-file',
            type=str,
            default='SmartTour_TouristPlaces_5_Per_Destination (1).csv',
            help='Path to the CSV file to import (default: SmartTour_TouristPlaces_5_Per_Destination (1).csv)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Perform a dry run without committing changes to the database',
        )

    def handle(self, *args, **options):
        csv_file_path = options['csv_file']
        dry_run = options['dry_run']

        if not os.path.exists(csv_file_path):
            raise CommandError(f"CSV file not found at: {csv_file_path}")

        self.stdout.write(f"Starting import from {csv_file_path} (dry_run={dry_run})...")

        with open(csv_file_path, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        total_rows = len(rows)
        self.stdout.write(f"Total rows found in CSV: {total_rows}")

        # Pre-fetch existing destinations
        destinations = {d.id: d for d in Destination.objects.all()}

        inserted_count = 0
        skipped_duplicates = 0
        failed_count = 0
        matched_destination_ids = set()
        destination_wise_imported = {}

        try:
            with transaction.atomic():
                for row_idx, row in enumerate(rows, start=1):
                    try:
                        dest_id_str = row['destination_id'].strip()
                        dest_id = int(dest_id_str)

                        if dest_id not in destinations:
                            self.stderr.write(
                                self.style.ERROR(f"Row {row_idx}: Destination ID {dest_id} does not exist in DB.")
                            )
                            failed_count += 1
                            continue

                        destination = destinations[dest_id]
                        matched_destination_ids.add(dest_id)

                        name = row['name'].strip()
                        slug = row['slug'].strip()
                        description = row['description'].strip()
                        category = row['category'].strip()
                        rating = float(row['rating'].strip())
                        entry_fee = Decimal(row['entry_fee'].strip())
                        opening_time = datetime.time.fromisoformat(row['opening_time'].strip())
                        closing_time = datetime.time.fromisoformat(row['closing_time'].strip())
                        visit_duration = float(row['visit_duration'].strip())
                        family_friendly = row['family_friendly'].strip() in ('1', 'True', 'true', True)
                        latitude = float(row['latitude'].strip())
                        longitude = float(row['longitude'].strip())
                        popularity = int(row['popularity'].strip())

                        # Check for existing attraction (by destination + slug/name, or global slug)
                        existing_place = TouristPlace.objects.filter(
                            models.Q(destination=destination, slug=slug) |
                            models.Q(destination=destination, name__iexact=name) |
                            models.Q(slug=slug)
                        ).first()

                        if existing_place:
                            self.stdout.write(
                                self.style.WARNING(
                                    f"Row {row_idx}: Skipped duplicate attraction '{name}' (slug: '{slug}') for destination '{destination.name}'"
                                )
                            )
                            skipped_duplicates += 1
                            continue

                        # Create new TouristPlace record
                        # Keep image NULL/blank as required (no placeholder)
                        place = TouristPlace(
                            destination=destination,
                            name=name,
                            slug=slug,
                            description=description,
                            image=None,
                            category=category,
                            rating=rating,
                            entry_fee=entry_fee,
                            opening_time=opening_time,
                            closing_time=closing_time,
                            visit_duration=visit_duration,
                            family_friendly=family_friendly,
                            latitude=latitude,
                            longitude=longitude,
                            popularity=popularity,
                        )
                        place.save()

                        inserted_count += 1
                        destination_wise_imported[destination.name] = (
                            destination_wise_imported.get(destination.name, 0) + 1
                        )

                    except Exception as row_exc:
                        self.stderr.write(
                            self.style.ERROR(f"Row {row_idx} failed: {row_exc}")
                        )
                        failed_count += 1
                        # If any row fails during real import, abort the transaction for atomicity
                        raise

                if dry_run:
                    self.stdout.write(self.style.NOTICE("Dry run requested - rolling back transaction."))
                    transaction.set_rollback(True)
                else:
                    self.stdout.write(self.style.SUCCESS("Transaction committed successfully."))

        except Exception as e:
            if not dry_run:
                self.stderr.write(self.style.ERROR(f"Import failed and rolled back: {e}"))
                raise

        final_attraction_count = TouristPlace.objects.count()

        self.stdout.write("\n" + "=" * 50)
        self.stdout.write("IMPORT SUMMARY")
        self.stdout.write("=" * 50)
        self.stdout.write(f"- CSV rows: {total_rows}")
        self.stdout.write(f"- Successfully matched Destination IDs: {len(matched_destination_ids)} ({sorted(matched_destination_ids)})")
        self.stdout.write(f"- Inserted: {inserted_count}")
        self.stdout.write(f"- Skipped duplicates: {skipped_duplicates}")
        self.stdout.write(f"- Failed: {failed_count}")
        self.stdout.write(f"- Final attraction count: {final_attraction_count}")
        self.stdout.write("- Destination-wise imported count:")
        for dest_name, count in sorted(destination_wise_imported.items()):
            self.stdout.write(f"    * {dest_name}: {count}")
        self.stdout.write("=" * 50)


if __name__ == '__main__':
    import sys
    import django

    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smarttour.settings')
    django.setup()

    from django.core.management import call_command
    call_command('import_attractions', *sys.argv[1:])
