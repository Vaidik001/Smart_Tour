import math
from datetime import datetime, timedelta
from itertools import groupby
from operator import attrgetter

from .models import (
    Destination,
    TouristPlace,
    Hotel,
    Restaurant,
    Transportation,
)


def _parse_interests(interests):
    """Convert comma-separated interests string to a lowercase set."""
    if not interests:
        return set()
    if isinstance(interests, list):
        return set(i.strip().lower() for i in interests if i.strip())
    return set(i.strip().lower() for i in interests.split(',') if i.strip())


def _parse_cuisines(cuisines):
    """Convert comma-separated cuisines string to a lowercase set."""
    if not cuisines:
        return set()
    if isinstance(cuisines, list):
        return set(c.strip().lower() for c in cuisines if c.strip())
    return set(c.strip().lower() for c in cuisines.split(',') if c.strip())


def recommend_destinations(prefs):

    interests = _parse_interests(prefs.get('interests', ''))
    budget = float(prefs.get('budget', 20000))
    days = int(prefs.get('days', 4))
    travel_type = prefs.get('travel_type', 'family')

    results = []
    for dest in Destination.objects.all():
        score = 0

        # Interest Match (30 points)
        dest_categories = set()
        for place in dest.places.all():
            dest_categories.add(place.category.lower())
        if interests:
            matched = interests & dest_categories
            score += int((len(matched) / len(interests)) * 30) if interests else 0
        else:
            score += 15  # neutral if no interests specified

        # Budget Match (20 points)
        dest_budget = float(dest.approximate_budget)
        if dest_budget <= budget:
            ratio = dest_budget / budget if budget > 0 else 1
            if ratio <= 0.5:
                score += 20
            elif ratio <= 0.8:
                score += 18
            else:
                score += 15
        else:
            over_ratio = budget / dest_budget if dest_budget > 0 else 0
            score += int(over_ratio * 10)

        # Travel Type Suitability (15 points)
        family_places = dest.places.filter(family_friendly=True).count()
        total_places = dest.places.count()
        if travel_type == 'family':
            if total_places > 0:
                score += int((family_places / total_places) * 15)
            else:
                score += 7
        elif travel_type == 'solo':
            score += 12
        elif travel_type == 'couple':
            score += 13
        elif travel_type == 'friends':
            score += 14

        # Rating (15 points)
        score += int((dest.rating / 5.0) * 15)

        # Duration Suitability (10 points)
        num_places = dest.places.count()
        if num_places >= days * 2:
            score += 10
        elif num_places >= days:
            score += 8
        elif num_places >= days * 0.5:
            score += 5
        else:
            score += 2

        # Popularity (10 points)
        score += int((dest.popularity / 100) * 10)

        score = min(score, 100)
        match_percent = int(score)
        results.append((dest, score, match_percent))

    results.sort(key=lambda x: x[1], reverse=True)
    return results


def recommend_places(destination, prefs, limit=15):

    interests = _parse_interests(prefs.get('interests', ''))
    budget = float(prefs.get('budget', 20000))
    days = int(prefs.get('days', 4))
    travel_type = prefs.get('travel_type', 'family')

    results = []
    for place in destination.places.all():
        score = 0

        # Interest/Category Match (30 points)
        if interests:
            if place.category.lower() in interests:
                score += 30
            else:
                score += 5
        else:
            score += 15

        # Rating (25 points)
        score += int((place.rating / 5.0) * 25)

        # Family Suitability (15 points)
        if travel_type == 'family' and place.family_friendly:
            score += 15
        elif travel_type == 'family' and not place.family_friendly:
            score += 3
        else:
            score += 10

        # Visit Duration Fit (15 points) — prefer places that fit well in a day
        if place.visit_duration <= 3:
            score += 15
        elif place.visit_duration <= 5:
            score += 12
        else:
            score += 6

        # Entry Fee budget friendliness (15 points)
        if float(place.entry_fee) == 0:
            score += 15
        elif float(place.entry_fee) <= 100:
            score += 12
        elif float(place.entry_fee) <= 500:
            score += 8
        else:
            score += 4

        score = min(score, 100)
        results.append((place, score, min(score, 100)))

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:limit]


def recommend_hotels(destination, prefs, limit=8):

    star_pref = int(prefs.get('hotel_star_preference', 3))
    hotel_budget = prefs.get('hotel_budget', 'moderate')
    travel_type = prefs.get('travel_type', 'family')

    results = []
    for hotel in destination.hotels.all():
        score = 0

        # Star Rating Match (25 points)
        if hotel.star_rating == star_pref:
            score += 25
        elif abs(hotel.star_rating - star_pref) == 1:
            score += 18
        else:
            score += 8

        # Budget Category Match (25 points)
        if hotel.price_category == hotel_budget:
            score += 25
        else:
            score += 10

        # Price Fit (20 points)
        days = int(prefs.get('days', 4))
        total_hotel_cost = float(hotel.price_per_night) * (days - 1) if days > 1 else float(hotel.price_per_night)
        total_budget = float(prefs.get('budget', 20000))
        hotel_budget_portion = total_budget * 0.4  # hotels should be ~40% of budget
        if total_hotel_cost <= hotel_budget_portion:
            score += 20
        elif total_hotel_cost <= hotel_budget_portion * 1.3:
            score += 12
        else:
            score += 4

        # Rating (15 points)
        score += int((hotel.rating / 5.0) * 15)

        # Family Friendliness (15 points)
        if travel_type == 'family' and hotel.family_friendly:
            score += 15
        elif travel_type == 'family' and not hotel.family_friendly:
            score += 3
        else:
            score += 10

        score = min(score, 100)
        results.append((hotel, score, min(score, 100)))

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:limit]


def recommend_restaurants(destination, prefs, limit=8):

    food_pref = prefs.get('food_preference', 'both')
    cuisine_pref = _parse_cuisines(prefs.get('cuisine_preference', ''))
    rest_budget = prefs.get('restaurant_budget', '$$')
    travel_type = prefs.get('travel_type', 'family')

    results = []
    for rest in destination.restaurants.all():
        score = 0

        # Food Type Match (30 points)
        if food_pref == 'both':
            score += 25
        elif rest.food_type == food_pref:
            score += 30
        elif rest.food_type == 'both':
            score += 22
        else:
            score += 5

        # Cuisine Match (25 points)
        if cuisine_pref:
            rest_cuisines = set(c.lower() for c in rest.get_cuisines_list())
            matched = cuisine_pref & rest_cuisines
            if matched:
                score += 25
            else:
                score += 5
        else:
            score += 12

        # Price Range Match (20 points)
        if rest.price_range == rest_budget:
            score += 20
        elif rest_budget == '$$' and rest.price_range in ('$', '$$$'):
            score += 12
        else:
            score += 8

        # Rating (15 points)
        score += int((rest.rating / 5.0) * 15)

        # Family Friendliness (10 points)
        if travel_type == 'family' and rest.family_friendly:
            score += 10
        else:
            score += 7

        score = min(score, 100)
        results.append((rest, score, min(score, 100)))

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:limit]


VALID_TRANSPORT_MODES = ('train', 'bus', 'flight', 'car')

# Intrinsic coordinates (lat, lon) for common Indian source cities not stored as Destinations.
_SOURCE_CITY_COORDS = {
    'ahmedabad': (23.0225, 72.5714),
    'mumbai': (19.0760, 72.8777),
    'delhi': (28.6139, 77.2090),
    'new delhi': (28.6139, 77.2090),
    'surat': (21.1702, 72.8311),
    'rajkot': (22.3039, 70.8022),
    'vadodara': (22.3072, 73.1812),
    'pune': (18.5204, 73.8567),
    'bangalore': (12.9716, 77.5946),
    'bengaluru': (12.9716, 77.5946),
    'chennai': (13.0827, 80.2707),
    'kolkata': (22.5726, 88.3639),
    'hyderabad': (17.3850, 78.4867),
    'indore': (22.7196, 75.8577),
    'bhopal': (23.2599, 77.4126),
    'nagpur': (21.1458, 79.0882),
    'lucknow': (26.8467, 80.9462),
    'chandigarh': (30.7333, 76.7794),
    'kochi': (9.9312, 76.2673),
    'gandhinagar': (23.2156, 72.6369),
    'bhavnagar': (21.7645, 72.1519),
    'jamnagar': (22.4707, 70.0577),
}


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _get_city_coords(city_name):
    """Return (latitude, longitude) for a Destination or known Indian city, or None."""
    if not city_name:
        return None
    cleaned = city_name.strip()
    dest = Destination.objects.filter(name__iexact=cleaned).first()
    if dest and (dest.latitude or dest.longitude):
        return (float(dest.latitude), float(dest.longitude))
    return _SOURCE_CITY_COORDS.get(cleaned.lower())


def _query_route_transports(source, destination_name):
    if not source or not destination_name:
        return Transportation.objects.none()
    qs = Transportation.objects.filter(
        source__iexact=source,
        destination_name__iexact=destination_name,
    ).exclude(transport_type='bike')
    if not qs.exists():
        qs = Transportation.objects.filter(
            source__iexact=source,
            destination_name__icontains=destination_name,
        ).exclude(transport_type='bike')
    return qs


def get_route_distance_km(source, destination_name, transport_type=None, existing_qs=None):

    if not source or not destination_name:
        return 0

    source = source.strip()
    destination_name = destination_name.strip()
    if existing_qs is None:
        existing_qs = _query_route_transports(source, destination_name)

    if existing_qs.exists():
        if transport_type == 'flight':
            flight_row = existing_qs.filter(transport_type='flight', distance_km__gt=0).first()
            if flight_row:
                return float(flight_row.distance_km)
            any_row = existing_qs.filter(distance_km__gt=0).first()
            if any_row:
                return round(float(any_row.distance_km) * 0.85)
        else:
            if transport_type:
                exact_row = existing_qs.filter(transport_type=transport_type, distance_km__gt=0).first()
                if exact_row:
                    return float(exact_row.distance_km)
            surface_row = existing_qs.filter(
                transport_type__in=('car', 'bus', 'train'),
                distance_km__gt=0,
            ).first()
            if surface_row:
                return float(surface_row.distance_km)
            any_row = existing_qs.filter(distance_km__gt=0).first()
            if any_row:
                dist = float(any_row.distance_km)
                return round(dist * 1.18) if any_row.transport_type == 'flight' else dist

    # Dynamic geographic fallback only if source is an active source or Destination in DB
    source_is_known = (
        Transportation.objects.filter(source__iexact=source).exists()
        or Destination.objects.filter(name__iexact=source).exists()
    )
    if not source_is_known:
        return 0

    src_coords = _get_city_coords(source)
    dest_coords = _get_city_coords(destination_name)
    if src_coords and dest_coords:
        air_km = max(50.0, _haversine_km(src_coords[0], src_coords[1], dest_coords[0], dest_coords[1]))
        if transport_type == 'flight':
            return float(round(air_km))
        return float(round(air_km * 1.25))

    return 0


def _format_duration(hours):
    total_minutes = max(30, int(round(hours * 60)))
    hrs, mins = divmod(total_minutes, 60)
    if mins == 0:
        return f'{hrs}h'
    return f'{hrs}h {mins}m'


def _build_estimated_transport(source, destination_name, transport_type, distance_km):
    dist = float(distance_km)
    if transport_type == 'train':
        cost = max(300, int(round((dist * 1.2) / 50.0) * 50))
        duration = _format_duration(dist / 60.0)
        comfort = 'High' if dist <= 500 else 'Moderate'
        notes = f'Estimated train fare from {source} to {destination_name} ({dist:.0f} km)'
    elif transport_type == 'bus':
        cost = max(400, int(round((dist * 1.6) / 50.0) * 50))
        duration = _format_duration(dist / 52.0)
        comfort = 'Moderate' if dist <= 700 else 'Low'
        notes = f'Estimated AC/Sleeper bus from {source} to {destination_name} ({dist:.0f} km)'
    elif transport_type == 'flight':
        cost = max(2500, int(round((dist * 5.0) / 100.0) * 100))
        duration = _format_duration(dist / 450.0 + 0.75)
        comfort = 'High'
        notes = f'Estimated flight route from {source} to {destination_name} ({dist:.0f} km)'
    else:  # car
        cost = max(800, int(round((dist * 6.0) / 100.0) * 100))
        duration = _format_duration(dist / 60.0)
        comfort = 'High' if dist <= 600 else 'Moderate'
        notes = f'Personal car road route from {source} to {destination_name} ({dist:.0f} km)'

    return Transportation(
        source=source,
        destination_name=destination_name,
        transport_type=transport_type,
        approximate_cost=cost,
        approximate_duration=duration,
        distance_km=dist,
        comfort_level=comfort,
        notes=notes,
    )


def _has_car_fuel_params(prefs):
    """Return True if user supplied personal car fuel/EV parameters."""
    fuel_type = (prefs.get('fuel_type') or '').strip().lower()
    if not fuel_type:
        return False
    if fuel_type == 'electric':
        return float(prefs.get('ev_efficiency') or 0) > 0 and float(prefs.get('ev_cost') or 0) > 0
    return float(prefs.get('mileage') or 0) > 0 and float(prefs.get('fuel_price') or 0) > 0


def _score_and_format_transport(t, prefs, travelers, budget, travel_type):
    """Score a Transportation item and compute total cost and recommendation reason."""
    if t.transport_type == 'car':
        if _has_car_fuel_params(prefs) and t.distance_km > 0:
            car_data = calculate_car_cost(
                fuel_type=prefs.get('fuel_type') or 'petrol',
                mileage=float(prefs.get('mileage') or 15),
                fuel_price=float(prefs.get('fuel_price') or 100),
                distance_km=float(t.distance_km),
                travelers=travelers,
                ev_efficiency=float(prefs.get('ev_efficiency') or 0) or None,
                ev_cost=float(prefs.get('ev_cost') or 0) or None,
            )
            total_cost = car_data['total']
            reason = (
                f'Estimated {car_data["fuel_label"].lower()} cost for '
                f'{car_data["round_trip_distance"]:,.0f}km round trip '
                f'({t.distance_km:,.0f}km each way).'
            )
        else:
            total_cost = float(t.approximate_cost)
            reason = 'Flexible travel with scenic stops, great for groups.'
    else:
        total_cost = float(t.approximate_cost) * travelers
        if t.transport_type == 'train':
            reason = f'Good balance of cost and comfort for your {travel_type} trip.'
        elif t.transport_type == 'bus':
            reason = 'Most economical option, great for budget travelers.'
        elif t.transport_type == 'flight':
            reason = 'Fastest option, saves travel time for short trips.'
        else:
            reason = 'Reasonable option for your trip.'

    score = 0
    transport_budget_portion = budget * 0.25
    if total_cost <= transport_budget_portion:
        score += 30
    elif total_cost <= transport_budget_portion * 1.5:
        score += 15
    else:
        score += 5

    if travel_type == 'family' and t.transport_type in ('train', 'car'):
        score += 20
    elif travel_type == 'solo' and t.transport_type in ('bus', 'train'):
        score += 20
    elif travel_type == 'couple' and t.transport_type in ('train', 'flight'):
        score += 18
    elif travel_type == 'friends' and t.transport_type in ('car', 'bus'):
        score += 18
    else:
        score += 10

    comfort = (t.comfort_level or '').lower()
    if comfort == 'high':
        score += 15
    elif comfort == 'moderate':
        score += 12
    else:
        score += 5

    return (t, score, reason, total_cost)


def recommend_transport(prefs, destination_name=None, source=None):

    if not prefs:
        prefs = {}

    if not source:
        source = prefs.get('source', '')
    if isinstance(source, str):
        source = source.strip()

    if destination_name and isinstance(destination_name, str):
        destination_name = destination_name.strip()

    if not source or not destination_name:
        return []

    transport_pref = (prefs.get('transport_preference') or 'suggest').strip().lower()
    if transport_pref not in (*VALID_TRANSPORT_MODES, 'suggest'):
        transport_pref = 'suggest'

    budget = float(prefs.get('budget', 20000))
    travelers = int(prefs.get('travelers', 2))
    travel_type = prefs.get('travel_type', 'family')

    all_transports = _query_route_transports(source, destination_name)

    # Manual selection: show ONLY the selected transportation mode
    if transport_pref != 'suggest':
        matched = all_transports.filter(transport_type=transport_pref).first()
        if matched:
            return [_score_and_format_transport(matched, prefs, travelers, budget, travel_type)]

        dist_km = get_route_distance_km(
            source, destination_name, transport_type=transport_pref, existing_qs=all_transports
        )
        if dist_km > 0:
            est_transport = _build_estimated_transport(source, destination_name, transport_pref, dist_km)
            return [_score_and_format_transport(est_transport, prefs, travelers, budget, travel_type)]

        return []

    # Suggest For Me: score all available options for this route
    if all_transports.exists():
        results = [
            _score_and_format_transport(t, prefs, travelers, budget, travel_type)
            for t in all_transports
        ]
        results.sort(key=lambda x: (-x[1], x[3]))
        return results

    # Dynamic route fallback if source is an active source/destination city with coordinates
    road_km = get_route_distance_km(source, destination_name, transport_type='train')
    air_km = get_route_distance_km(source, destination_name, transport_type='flight')
    if road_km > 0:
        results = []
        for mode in VALID_TRANSPORT_MODES:
            dist = air_km if mode == 'flight' and air_km > 0 else road_km
            est = _build_estimated_transport(source, destination_name, mode, dist)
            results.append(_score_and_format_transport(est, prefs, travelers, budget, travel_type))
        results.sort(key=lambda x: (-x[1], x[3]))
        return results

    return []


def calculate_car_cost(fuel_type, mileage, fuel_price, distance_km, travelers=1,
                       toll=600, parking=300, ev_efficiency=None, ev_cost=None):

    round_trip = distance_km * 2

    if fuel_type == 'electric' and ev_efficiency and ev_cost:
        fuel_required = round_trip / ev_efficiency
        fuel_cost = fuel_required * ev_cost
        fuel_label = 'Electricity'
        unit = 'kWh'
    else:
        fuel_required = round_trip / mileage if mileage > 0 else 0
        fuel_cost = fuel_required * fuel_price
        fuel_label = 'Fuel'
        unit = 'L'

    total = fuel_cost + toll + parking
    per_person = total / travelers if travelers > 0 else total

    return {
        'fuel_label': fuel_label,
        'fuel_required': round(fuel_required, 2),
        'unit': unit,
        'fuel_cost': round(fuel_cost, 0),
        'toll': toll,
        'parking': parking,
        'total': round(total, 0),
        'per_person': round(per_person, 0),
        'round_trip_distance': round_trip,
        'fuel_type': fuel_type,
    }


def calculate_trip_budget(destination, prefs, hotel, restaurants, transport_cost,
                          itinerary_places, days, travelers):
    """
    Calculate the total estimated trip budget.

    Returns dict with detailed breakdown.
    """
    days_int = int(days)
    travelers_int = int(travelers)

    # Hotel cost (nights = days - 1, minimum 1)
    nights = max(days_int - 1, 1)
    hotel_cost = float(hotel.price_per_night) * nights if hotel else 0

    # Food cost (per person per day)
    food_per_person_per_day = 400  # default moderate
    if prefs.get('restaurant_budget') == '$':
        food_per_person_per_day = 250
    elif prefs.get('restaurant_budget') == '$$$':
        food_per_person_per_day = 700
    food_cost = food_per_person_per_day * travelers_int * days_int

    # Transportation cost (total for all travelers)
    transport_total = float(transport_cost)

    # Entry fees
    entry_fees = sum(float(p.entry_fee) for p in itinerary_places) * travelers_int

    # Miscellaneous (local transport, shopping, etc.)
    misc_per_day = 300 * travelers_int
    misc_cost = misc_per_day * days_int

    # Total
    estimated_total = hotel_cost + food_cost + transport_total + entry_fees + misc_cost

    return {
        'hotel': round(hotel_cost, 0),
        'food': round(food_cost, 0),
        'transport': round(transport_total, 0),
        'entry_fees': round(entry_fees, 0),
        'misc': round(misc_cost, 0),
        'estimated_total': round(estimated_total, 0),
        'user_budget': float(prefs.get('budget', 20000)),
        'remaining': round(float(prefs.get('budget', 20000)) - estimated_total, 0),
        'is_over_budget': estimated_total > float(prefs.get('budget', 20000)),
    }


def generate_itinerary(places, days, start_date=None):

    itinerary = []
    current_time = datetime.strptime('09:00', '%H:%M')
    lunch_added = False
    places_per_day = []
    day = 1
    hours_used = 0.0
    max_hours_per_day = 9.0  # 09:00 to 18:00 with breaks

    sorted_places = sorted(places, key=lambda p: (-p.rating, -p.popularity))

    for place in sorted_places:
        if day > days:
            break

        duration = place.visit_duration
        # Check if place fits in remaining day time
        if hours_used + duration > max_hours_per_day:
            # Save current day and move to next
            if places_per_day:
                itinerary.append({
                    'day': day,
                    'items': places_per_day,
                })
            day += 1
            places_per_day = []
            hours_used = 0.0
            current_time = datetime.strptime('09:00', '%H:%M')
            lunch_added = False

        if day > days:
            break

        # Check closing time — if visit would exceed closing, move to next day
        end_time = current_time + timedelta(hours=duration)
        closing = datetime.combine(current_time.date(), place.closing_time)
        if end_time > closing + timedelta(hours=1):
            if places_per_day:
                itinerary.append({'day': day, 'items': places_per_day})
            day += 1
            places_per_day = []
            hours_used = 0.0
            current_time = datetime.strptime('09:00', '%H:%M')
            lunch_added = False
            end_time = current_time + timedelta(hours=duration)

        if day > days:
            break

        # Add lunch break before afternoon places
        if not lunch_added and current_time.hour >= 12 and current_time.hour < 14:
            lunch_end = current_time + timedelta(hours=1)
            places_per_day.append({
                'type': 'lunch',
                'time': current_time.strftime('%I:%M %p'),
                'end_time': lunch_end.strftime('%I:%M %p'),
                'title': 'Lunch Break',
                'icon': 'bi-cup-straw',
            })
            current_time = lunch_end
            hours_used += 1
            lunch_added = True
            end_time = current_time + timedelta(hours=duration)

        places_per_day.append({
            'type': 'place',
            'time': current_time.strftime('%I:%M %p'),
            'end_time': end_time.strftime('%I:%M %p'),
            'place': place,
            'title': place.name,
            'icon': place.get_category_icon(),
        })
        current_time = end_time
        hours_used += duration

    # Save last day
    if places_per_day and day <= days:
        itinerary.append({'day': day, 'items': places_per_day})

    return itinerary


def optimize_budget(destination, prefs, current_budget, hotel, restaurants, transport_cost,
                    itinerary_places, days, travelers):

    changes = []
    new_hotel = hotel
    new_restaurants = restaurants
    new_places = list(itinerary_places)
    new_transport_cost = transport_cost

    budget_limit = float(prefs.get('budget', 20000))

    # Strategy 1: Cheaper hotel
    cheaper_hotels = destination.hotels.filter(
        price_per_night__lt=hotel.price_per_night
    ).order_by('price_per_night')

    if cheaper_hotels.exists():
        new_hotel = cheaper_hotels.first()
        savings = float(hotel.price_per_night) - float(new_hotel.price_per_night)
        nights = max(int(days) - 1, 1)
        total_savings = savings * nights
        changes.append(f'Switched to {new_hotel.name} (saves ₹{total_savings:,.0f} on hotel)')

    # Strategy 2: Cheaper restaurants
    if restaurants:
        cheaper_rests = destination.restaurants.filter(
            price_range__lt=restaurants[0].price_range
        ) if restaurants else []
        if cheaper_rests.exists():
            new_restaurants = list(cheaper_rests[:len(restaurants)])
            changes.append('Suggested more budget-friendly restaurants')

    # Strategy 3: Remove expensive places (entry fee > 500)
    expensive_places = [p for p in new_places if float(p.entry_fee) > 500]
    if expensive_places:
        savings = sum(float(p.entry_fee) for p in expensive_places) * int(travelers)
        new_places = [p for p in new_places if float(p.entry_fee) <= 500]
        changes.append(f'Removed {len(expensive_places)} expensive activity(s) (saves ₹{savings:,.0f})')

    # Recalculate budget
    new_budget = calculate_trip_budget(
        destination, prefs, new_hotel, new_restaurants,
        new_transport_cost, new_places, days, travelers
    )

    return {
        'new_hotel': new_hotel,
        'new_restaurants': new_restaurants,
        'new_places': new_places,
        'new_budget': new_budget,
        'changes': changes,
    }
