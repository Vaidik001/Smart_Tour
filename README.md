# SmartTour — Smart Tourism Recommendation & Trip Planning System

A Django-based tourism recommendation and trip-planning platform. Users enter
travel preferences and SmartTour recommends destinations, attractions,
hotels, restaurants and transportation, builds a day-wise itinerary,
estimates a budget, offers to optimize an over-budget trip, and lets users
save trips, download a PDF plan, and leave reviews.

This is **not** a booking site — there is no payment or booking flow.
Hotel/restaurant "Check Availability" buttons link out to external sites.

## Stack

Python · Django · Django Templates · HTML/CSS/JS · SQLite · ReportLab (PDF)

## Setup (PyCharm / Windows or any OS)

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py seed_data
python manage.py createsuperuser
python manage.py runserver
```

Visit:
- Site: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

`seed_data` populates 12 Indian destinations with attractions, hotels,
restaurants and inter-city transportation options so the app is fully
demo-able immediately after setup. It is safe to re-run — it clears and
re-seeds destination-related data each time.

## App structure

- `accounts` — registration, login/logout, dashboard, profile
- `destinations` — destinations & attractions, seed_data command
- `hotels` / `restaurants` / `transportation` — recommendation source data
- `recommendations` — the scoring engine (`services.py`) that produces
  match-percentage recommendations with no external AI API
- `trips` — trip planning form, itinerary generation, budget calculation,
  over-budget optimization, save/view/delete trips, PDF export (ReportLab)
- `reviews` — 1–5 star trip reviews with optional comment

## Notes

- All prices/costs shown are approximate estimates, clearly labeled as such.
- Images fall back to bundled SVG placeholders (`static/images/default-*.svg`)
  whenever a destination/place/hotel/restaurant has no uploaded photo, so the
  UI never shows a broken image icon.
- Users can only view/edit/delete their own trips and reviews (enforced in
  views via `request.user` filtering + `login_required`).
