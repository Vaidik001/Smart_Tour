import secrets
from datetime import date, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction, IntegrityError
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings

from .models import (
    UserProfile,
    UserPreference,
    Destination,
    TouristPlace,
    Hotel,
    Restaurant,
    Transportation,
    Trip,
    TripPlace,
    TripRestaurant,
    Review,
    PasswordResetOTP,
    FAQ,
)
from .forms import (
    RegisterForm,
    LoginForm,
    ProfileEditForm,
    TripPlanForm,
    ReviewForm,
    RequestOTPForm,
    VerifyOTPForm,
    SetNewPasswordForm,
)
from .recommendations import (
    VALID_TRANSPORT_MODES,
    recommend_destinations,
    recommend_places,
    recommend_hotels,
    recommend_restaurants,
    recommend_transport,
    get_route_distance_km,
    calculate_car_cost,
    calculate_trip_budget,
    generate_itinerary,
    optimize_budget,
)
from .pdf import generate_trip_pdf

def home(request):
    featured = Destination.objects.filter(is_featured=True)[:6]
    all_destinations = Destination.objects.all()[:12]
    context = {
        'featured_destinations': featured,
        'all_destinations': all_destinations,
    }
    return render(request, 'smarttour_app/home.html', context)


def about(request):
    """About SmartTour page view."""
    return render(request, 'smarttour_app/about.html')


def destination_list(request):
    destinations = Destination.objects.all()
    state = request.GET.get('state')
    if state:
        destinations = destinations.filter(state__icontains=state)
    search = request.GET.get('q')
    if search:
        destinations = destinations.filter(name__icontains=search) | destinations.filter(state__icontains=search)
    context = {'destinations': destinations}
    return render(request, 'smarttour_app/destinations/destination_list.html', context)


def destination_detail(request, slug):
    destination = get_object_or_404(Destination, slug=slug)
    places = destination.places.all()
    context = {
        'destination': destination,
        'places': places,
    }
    return render(request, 'smarttour_app/destinations/destination_detail.html', context)


def place_detail(request, slug):
    place = get_object_or_404(TouristPlace, slug=slug)
    nearby_hotels = Hotel.objects.filter(destination=place.destination)[:3]
    nearby_restaurants = Restaurant.objects.filter(destination=place.destination)[:3]

    context = {
        'place': place,
        'nearby_hotels': nearby_hotels,
        'nearby_restaurants': nearby_restaurants,
    }
    return render(request, 'smarttour_app/destinations/place_detail.html', context)


def attraction_list(request):
    places = TouristPlace.objects.select_related('destination').order_by('destination_id', 'id')

    dest = request.GET.get('destination')
    if dest:
        places = places.filter(destination__slug=dest)

    category = request.GET.get('category')
    if category:
        places = places.filter(category=category)

    destinations = Destination.objects.all()
    context = {
        'places': places,
        'destinations': destinations,
    }
    return render(request, 'smarttour_app/attractions/attraction_list.html', context)


@require_GET
def faq_list_api(request):

    faqs = list(
        FAQ.objects.filter(is_active=True)
        .order_by('display_order', 'id')
        .values('id', 'question', 'answer')
    )
    return JsonResponse({'faqs': faqs})





def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserPreference.objects.get_or_create(user=user)
            login(request, user)
            messages.success(request, 'Welcome to SmartTour! Your account has been created.')
            return redirect('dashboard')
    else:
        form = RegisterForm()
    return render(request, 'smarttour_app/accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            if '@' in username:
                try:
                    user_obj = User.objects.get(email__iexact=username)
                    username = user_obj.username
                except User.DoesNotExist:
                    pass
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()
    return render(request, 'smarttour_app/accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


def send_otp_email(user, otp):
    subject = 'SmartTour Password Reset OTP'
    message = (
        f"Hello,\n\n"
        f"Your SmartTour password reset OTP is:\n\n"
        f"{otp}\n\n"
        f"This OTP is valid for 5 minutes.\n\n"
        f"If you did not request this, please ignore this email.\n\n"
        f"Regards,\n"
        f"SmartTour Team"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def password_reset_request_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RequestOTPForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email'].strip()
            user = User.objects.filter(email__iexact=email).first()

            if user and user.is_active:
                # Invalidate any prior active OTPs for this user
                PasswordResetOTP.objects.filter(user=user, is_used=False).update(is_used=True)

                # Generate 6-digit numeric OTP
                raw_otp = f"{secrets.randbelow(900000) + 100000}"
                expires_at = timezone.now() + timedelta(minutes=5)

                otp_record = PasswordResetOTP(
                    user=user,
                    expires_at=expires_at,
                )
                otp_record.set_otp(raw_otp)
                otp_record.save()

                try:
                    send_otp_email(user, raw_otp)
                except Exception:
                    messages.error(request, 'Unable to send email at this moment. Please check server SMTP configuration.')
                    return render(request, 'smarttour_app/accounts/password_reset_form.html', {'form': form})

                request.session['reset_user_id'] = user.id
                request.session['reset_email'] = email
                messages.success(request, 'A 6-digit OTP has been sent to your email.')
                return redirect('verify_otp')
            else:
                # Generic anti-enumeration response
                messages.info(request, 'If an account exists with this email, an OTP has been sent.')
                return render(request, 'smarttour_app/accounts/password_reset_form.html', {
                    'form': form,
                    'generic_sent': True,
                })
    else:
        form = RequestOTPForm()

    return render(request, 'smarttour_app/accounts/password_reset_form.html', {'form': form})


def verify_otp_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    user_id = request.session.get('reset_user_id')
    if not user_id:
        messages.error(request, 'Please enter your email first.')
        return redirect('password_reset')

    user = get_object_or_404(User, pk=user_id)
    email = request.session.get('reset_email', user.email)

    if request.method == 'POST':
        form = VerifyOTPForm(request.POST)
        if form.is_valid():
            entered_otp = form.cleaned_data['otp']
            otp_record = PasswordResetOTP.objects.filter(
                user=user,
                is_used=False,
            ).order_by('-created_at').first()

            if not otp_record or otp_record.is_expired():
                messages.error(request, 'OTP has expired. Please request a new OTP.')
            elif otp_record.attempts >= 5:
                otp_record.is_used = True
                otp_record.save()
                messages.error(request, 'Too many incorrect attempts. Please request a new OTP.')
            else:
                otp_record.attempts += 1
                otp_record.save()
                if otp_record.check_otp(entered_otp):
                    request.session['otp_verified_user_id'] = user.id
                    request.session['active_otp_id'] = otp_record.id
                    messages.success(request, 'OTP verified successfully. Please enter your new password.')
                    return redirect('reset_password')
                else:
                    messages.error(request, 'Invalid OTP. Please try again.')
    else:
        form = VerifyOTPForm()

    return render(request, 'smarttour_app/accounts/verify_otp.html', {
        'form': form,
        'email': email,
    })


def resend_otp_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    user_id = request.session.get('reset_user_id')
    if not user_id:
        messages.error(request, 'Please enter your email first.')
        return redirect('password_reset')

    user = get_object_or_404(User, pk=user_id)

    # Invalidate previous active OTPs
    PasswordResetOTP.objects.filter(user=user, is_used=False).update(is_used=True)

    # Generate new 6-digit OTP
    raw_otp = f"{secrets.randbelow(900000) + 100000}"
    expires_at = timezone.now() + timedelta(minutes=5)

    otp_record = PasswordResetOTP(
        user=user,
        expires_at=expires_at,
    )
    otp_record.set_otp(raw_otp)
    otp_record.save()

    try:
        send_otp_email(user, raw_otp)
        messages.success(request, 'A new 6-digit OTP has been sent to your email.')
    except Exception:
        messages.error(request, 'Failed to send OTP email. Please try again later.')

    return redirect('verify_otp')


def reset_password_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    verified_user_id = request.session.get('otp_verified_user_id')
    if not verified_user_id:
        messages.error(request, 'Session expired or OTP not verified. Please start again.')
        return redirect('password_reset')

    user = get_object_or_404(User, pk=verified_user_id)

    if request.method == 'POST':
        form = SetNewPasswordForm(request.POST)
        if form.is_valid():
            new_password = form.cleaned_data['new_password1']
            user.set_password(new_password)
            user.save()

            # Mark all OTPs for this user as used
            PasswordResetOTP.objects.filter(user=user).update(is_used=True)

            # Clear reset session data
            request.session.pop('reset_user_id', None)
            request.session.pop('reset_email', None)
            request.session.pop('otp_verified_user_id', None)
            request.session.pop('active_otp_id', None)

            messages.success(request, 'Your password has been reset successfully! You can now log in.')
            return redirect('login')
    else:
        form = SetNewPasswordForm()

    return render(request, 'smarttour_app/accounts/reset_password.html', {'form': form})


@login_required
def dashboard_view(request):
    user_trips = Trip.objects.filter(user=request.user).order_by('-created_at')[:5]
    total_trips = Trip.objects.filter(user=request.user).count()
    total_reviews = Review.objects.filter(user=request.user).count()

    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    preferences, _ = UserPreference.objects.get_or_create(user=request.user)

    context = {
        'user_trips': user_trips,
        'total_trips': total_trips,
        'total_reviews': total_reviews,
        'profile': profile,
        'preferences': preferences,
    }
    return render(request, 'smarttour_app/accounts/dashboard.html', context)


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('profile')
    else:
        form = ProfileEditForm(instance=profile)
    return render(request, 'smarttour_app/accounts/profile.html', {'form': form, 'profile': profile})



def hotel_list(request):
    hotels = Hotel.objects.select_related('destination').order_by('destination_id', 'id')

    star = request.GET.get('star')
    if star:
        hotels = hotels.filter(star_rating=star)

    dest = request.GET.get('destination')
    if dest:
        hotels = hotels.filter(destination__slug=dest)

    budget_cat = request.GET.get('budget')
    if budget_cat:
        hotels = hotels.filter(price_category=budget_cat)

    destinations = Destination.objects.all()
    context = {
        'hotels': hotels,
        'destinations': destinations,
    }
    return render(request, 'smarttour_app/hotels/hotel_list.html', context)


def hotel_detail(request, pk):
    hotel = get_object_or_404(Hotel, pk=pk)
    context = {'hotel': hotel}
    return render(request, 'smarttour_app/hotels/hotel_detail.html', context)



def restaurant_list(request):
    restaurants = Restaurant.objects.select_related('destination').order_by('destination_id', 'id')

    food_type = request.GET.get('food_type')
    if food_type:
        restaurants = restaurants.filter(food_type=food_type)

    dest = request.GET.get('destination')
    if dest:
        restaurants = restaurants.filter(destination__slug=dest)

    cuisine = request.GET.get('cuisine')
    if cuisine:
        restaurants = restaurants.filter(cuisine__icontains=cuisine)

    price = request.GET.get('price')
    if price:
        restaurants = restaurants.filter(price_range=price)

    destinations = Destination.objects.all()
    context = {
        'restaurants': restaurants,
        'destinations': destinations,
    }
    return render(request, 'smarttour_app/restaurants/restaurant_list.html', context)


def restaurant_detail(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    context = {'restaurant': restaurant}
    return render(request, 'smarttour_app/restaurants/restaurant_detail.html', context)



def transport_list(request):
    transports = Transportation.objects.exclude(transport_type='bike')
    destinations = Destination.objects.all()
    context = {
        'transports': transports,
        'destinations': destinations,
    }
    return render(request, 'smarttour_app/transportation/transport.html', context)



@login_required
def recommendations_view(request):
    prefs = request.session.get('trip_prefs')
    if not prefs:
        messages.info(request, 'Please fill out the trip planning form first.')
        return redirect('plan_trip')

    dest_results = recommend_destinations(prefs)

    selected_dest_slug = prefs.get('destination')
    if selected_dest_slug:
        try:
            selected_dest = Destination.objects.get(slug=selected_dest_slug)
            dest_results = [(d, s, m) for d, s, m in dest_results if d.slug != selected_dest_slug]
            dest_results.insert(0, (selected_dest, 100, 100))
        except Destination.DoesNotExist:
            pass

    top_dest = dest_results[0][0] if dest_results else None

    place_results = []
    hotel_results = []
    restaurant_results = []
    transport_results = []

    if top_dest:
        place_results = recommend_places(top_dest, prefs)
        hotel_results = recommend_hotels(top_dest, prefs)
        restaurant_results = recommend_restaurants(top_dest, prefs)
        transport_results = recommend_transport(prefs, top_dest.name, source=prefs.get('source'))

    context = {
        'prefs': prefs,
        'dest_results': dest_results[:8],
        'top_dest': top_dest,
        'place_results': place_results,
        'hotel_results': hotel_results,
        'restaurant_results': restaurant_results,
        'transport_results': transport_results,
    }
    return render(request, 'smarttour_app/recommendations/recommendations.html', context)



def save_or_update_user_preference(user, **pref_data):

    pref = UserPreference.objects.filter(user=user).first()
    if pref:
        for field, value in pref_data.items():
            setattr(pref, field, value)
        pref.save()
        # Clean up any potential legacy duplicate rows safely without affecting Trip data
        UserPreference.objects.filter(user=user).exclude(id=pref.id).delete()
    else:
        pref = UserPreference.objects.create(user=user, **pref_data)
    return pref


@login_required
def plan_trip(request):
    if request.method == 'POST':
        form = TripPlanForm(request.POST)
        if form.is_valid():
            # Update the user's current/default UserPreference record in database
            save_or_update_user_preference(
                user=request.user,
                travel_type=form.cleaned_data['travel_type'],
                budget=form.cleaned_data['budget'],
                preferred_days=form.cleaned_data['days'],
                interests=','.join(form.cleaned_data['interests']),
                hotel_star_preference=int(form.cleaned_data['hotel_star_preference']),
                hotel_budget=form.cleaned_data['hotel_budget'],
                food_preference=form.cleaned_data['food_preference'],
                cuisine_preference=','.join(form.cleaned_data['cuisine_preference']),
                restaurant_budget=form.cleaned_data['restaurant_budget'],
                transport_preference=form.cleaned_data['transport_preference'],
            )

            prefs = {
                'source': form.cleaned_data.get('source', '').strip() if form.cleaned_data.get('source') else '',
                'destination': form.cleaned_data['destination'],
                'days': form.cleaned_data['days'],
                'travel_date': form.cleaned_data['travel_date'].isoformat() if form.cleaned_data['travel_date'] else '',
                'travelers': form.cleaned_data['travelers'],
                'budget': str(form.cleaned_data['budget']),
                'travel_type': form.cleaned_data['travel_type'],
                'interests': ','.join(form.cleaned_data['interests']),
                'hotel_star_preference': form.cleaned_data['hotel_star_preference'],
                'hotel_budget': form.cleaned_data['hotel_budget'],
                'food_preference': form.cleaned_data['food_preference'],
                'cuisine_preference': ','.join(form.cleaned_data['cuisine_preference']),
                'restaurant_budget': form.cleaned_data['restaurant_budget'],
                'transport_preference': form.cleaned_data['transport_preference'],
                'fuel_type': form.cleaned_data.get('fuel_type', ''),
                'mileage': form.cleaned_data.get('mileage', 0) or 0,
                'fuel_price': form.cleaned_data.get('fuel_price', 0) or 0,
                'ev_efficiency': form.cleaned_data.get('ev_efficiency', 0) or 0,
                'ev_cost': form.cleaned_data.get('ev_cost', 0) or 0,
            }
            request.session['trip_prefs'] = prefs
            return redirect('recommendations')
    else:
        initial_data = {}
        user_pref = UserPreference.objects.filter(user=request.user).first()
        if user_pref:
            pref_transport = user_pref.transport_preference
            if pref_transport not in (*VALID_TRANSPORT_MODES, 'suggest'):
                pref_transport = 'suggest'
            initial_data = {
                'days': user_pref.preferred_days,
                'budget': user_pref.budget,
                'travel_type': user_pref.travel_type,
                'interests': user_pref.get_interests_list(),
                'hotel_star_preference': user_pref.hotel_star_preference,
                'hotel_budget': user_pref.hotel_budget,
                'food_preference': user_pref.food_preference,
                'cuisine_preference': user_pref.get_cuisines_list(),
                'restaurant_budget': user_pref.restaurant_budget,
                'transport_preference': pref_transport,
            }

        session_prefs = request.session.get('trip_prefs')
        if session_prefs:
            for trip_field in (
                'source', 'destination', 'travel_date', 'travelers',
                'fuel_type', 'mileage', 'fuel_price', 'ev_efficiency', 'ev_cost',
            ):
                if session_prefs.get(trip_field):
                    initial_data[trip_field] = session_prefs[trip_field]

        dest_slug = request.GET.get('destination')
        if dest_slug:
            initial_data['destination'] = dest_slug

        src = request.GET.get('source')
        if src:
            initial_data['source'] = src

        form = TripPlanForm(initial=initial_data)

    available_sources = list(
        Transportation.objects.values_list('source', flat=True).distinct().order_by('source')
    )
    context = {
        'form': form,
        'available_sources': available_sources,
    }
    return render(request, 'smarttour_app/trips/plan_trip.html', context)


@login_required
def generate_trip(request):
    prefs = request.session.get('trip_prefs')
    if not prefs:
        messages.info(request, 'Please fill out the trip planning form first.')
        return redirect('plan_trip')

    dest_slug = prefs.get('destination')
    if not dest_slug:
        messages.error(request, 'Please select a destination.')
        return redirect('plan_trip')

    source = prefs.get('source', '').strip()
    if not source:
        messages.error(request, 'Please select a starting city (Source).')
        return redirect('plan_trip')

    destination = get_object_or_404(Destination, slug=dest_slug)
    place_results = recommend_places(destination, prefs)
    hotel_results = recommend_hotels(destination, prefs)
    restaurant_results = recommend_restaurants(destination, prefs)
    transport_results = recommend_transport(prefs, destination.name, source=source)

    days = int(prefs.get('days', 4))
    num_places = min(len(place_results), days * 3)
    selected_places = [p[0] for p in place_results[:num_places]]

    itinerary = generate_itinerary(selected_places, days)
    selected_hotel = hotel_results[0][0] if hotel_results else None
    selected_restaurants = [r[0] for r in restaurant_results[:3]]

    car_cost_data = None
    transport_pref = (prefs.get('transport_preference') or 'suggest').strip().lower()
    if transport_pref not in (*VALID_TRANSPORT_MODES, 'suggest'):
        transport_pref = 'suggest'

    transport_display_map = dict(Trip.TRANSPORT_TYPES)
    transport_type = transport_pref
    transport_type_display = transport_display_map.get(transport_type, transport_type.title())
    transport_cost = 0
    transport_reason = ''

    if transport_pref == 'car':
        fuel_type = prefs.get('fuel_type') or 'petrol'
        mileage = float(prefs.get('mileage') or 15)
        fuel_price = float(prefs.get('fuel_price') or 100)
        ev_efficiency = float(prefs.get('ev_efficiency') or 0) or None
        ev_cost = float(prefs.get('ev_cost') or 0) or None

        distance = get_route_distance_km(source, destination.name, transport_type='car')

        if distance > 0:
            car_cost_data = calculate_car_cost(
                fuel_type=fuel_type,
                mileage=mileage,
                fuel_price=fuel_price,
                distance_km=distance,
                travelers=int(prefs.get('travelers', 2)),
                ev_efficiency=ev_efficiency,
                ev_cost=ev_cost,
            )
            transport_cost = car_cost_data['total']
            transport_type = 'car'
            transport_type_display = 'Personal Car'
            transport_reason = (
                f'Estimated {car_cost_data["fuel_label"].lower()} cost for '
                f'{car_cost_data["round_trip_distance"]:,.0f}km round trip '
                f'({distance:,.0f}km each way, {source} to {destination.name}).'
            )
        else:
            transport_cost = 0
            transport_type = 'car'
            transport_type_display = 'Personal Car'
            transport_reason = f'Personal Car selected for {source} to {destination.name}.'
    else:
        if transport_results:
            top_transport = transport_results[0]
            transport_cost = top_transport[3]
            if transport_pref in VALID_TRANSPORT_MODES:
                transport_type = transport_pref
            else:
                transport_type = top_transport[0].transport_type
            transport_type_display = transport_display_map.get(transport_type, transport_type.title())
            transport_reason = top_transport[2]
        else:
            transport_cost = 0
            transport_type = transport_pref if transport_pref in VALID_TRANSPORT_MODES else 'train'
            transport_type_display = transport_display_map.get(transport_type, transport_type.title())
            transport_reason = ''

    budget_data = calculate_trip_budget(
        destination, prefs, selected_hotel, selected_restaurants,
        transport_cost, selected_places, days, prefs.get('travelers', 2)
    )

    trip_data = {
        'source': source,
        'destination_id': destination.id,
        'destination_slug': destination.slug,
        'destination_name': destination.name,
        'days': days,
        'travelers': prefs.get('travelers', 2),
        'budget': prefs.get('budget', '20000'),
        'travel_type': prefs.get('travel_type', 'family'),
        'interests': prefs.get('interests', ''),
        'transport_type': transport_type,
        'transport_type_display': transport_type_display,
        'transport_cost': str(transport_cost),
        'transport_reason': transport_reason,
        'hotel_id': selected_hotel.id if selected_hotel else None,
        'restaurant_ids': [r.id for r in selected_restaurants],
        'place_ids': [p.id for p in selected_places],
        'budget_data': budget_data,
        'car_cost_data': car_cost_data,
    }
    request.session['trip_data'] = trip_data

    context = {
        'destination': destination,
        'itinerary': itinerary,
        'selected_hotel': selected_hotel,
        'selected_restaurants': selected_restaurants,
        'selected_places': selected_places,
        'budget_data': budget_data,
        'car_cost_data': car_cost_data,
        'transport_type': transport_type,
        'transport_type_display': transport_type_display,
        'transport_cost': transport_cost,
        'transport_reason': transport_reason,
        'hotel_results': hotel_results,
        'restaurant_results': restaurant_results,
        'place_results': place_results,
        'prefs': prefs,
    }
    return render(request, 'smarttour_app/trips/itinerary.html', context)


@login_required
def save_trip(request):
    if request.method != 'POST':
        return redirect('plan_trip')

    trip_data = request.session.get('trip_data')
    prefs = request.session.get('trip_prefs')
    if not trip_data or not prefs:
        messages.error(request, 'No trip data found. Please plan a trip first.')
        return redirect('plan_trip')

    destination = get_object_or_404(Destination, id=trip_data['destination_id'])

    with transaction.atomic():
        title = f"{destination.name} {prefs.get('travel_type', 'Trip').title()} Trip"

        start_date = None
        end_date = None
        if prefs.get('travel_date'):
            try:
                start_date = date.fromisoformat(prefs['travel_date'])
                end_date = start_date + timedelta(days=int(prefs.get('days', 4)) - 1)
            except (ValueError, TypeError):
                pass

        trip = Trip.objects.create(
            user=request.user,
            source=prefs.get('source', '').strip() or trip_data.get('source', '').strip(),
            destination=destination,
            title=title,
            start_date=start_date,
            end_date=end_date,
            days=int(prefs.get('days', 4)),
            travelers=int(prefs.get('travelers', 2)),
            budget=float(prefs.get('budget', 20000)),
            estimated_cost=float(trip_data['budget_data']['estimated_total']),
            travel_type=prefs.get('travel_type', 'family'),
            interests=prefs.get('interests', ''),
            food_preference=prefs.get('food_preference', 'both'),
            cuisine_preference=prefs.get('cuisine_preference', ''),
            hotel_star_preference=int(prefs.get('hotel_star_preference', 3)),
            hotel_budget=prefs.get('hotel_budget', 'moderate'),
            restaurant_budget=prefs.get('restaurant_budget', '$$'),
            transport_preference=prefs.get('transport_preference', 'suggest'),
            transportation_type=trip_data['transport_type'],
            transport_cost=float(trip_data['transport_cost']),
        )

        if trip_data.get('hotel_id'):
            hotel = Hotel.objects.get(id=trip_data['hotel_id'])
            trip.selected_hotel = hotel
            trip.save()

        place_ids = trip_data.get('place_ids', [])
        places = list(TouristPlace.objects.filter(id__in=place_ids))
        itinerary = generate_itinerary(places, int(prefs.get('days', 4)))

        order = 0
        for day_info in itinerary:
            for item in day_info['items']:
                if item['type'] == 'place':
                    TripPlace.objects.create(
                        trip=trip,
                        place=item['place'],
                        day_number=day_info['day'],
                        order=order,
                        visit_time=item.get('time', ''),
                    )
                    order += 1

        for rest_id in trip_data.get('restaurant_ids', []):
            try:
                rest = Restaurant.objects.get(id=rest_id)
                TripRestaurant.objects.create(trip=trip, restaurant=rest)
            except Restaurant.DoesNotExist:
                pass

    messages.success(request, f'Your trip "{trip.title}" has been saved!')
    return redirect('trip_detail', pk=trip.pk)


@login_required
def my_trips(request):
    trips = Trip.objects.filter(user=request.user).order_by('-created_at')
    context = {'trips': trips}
    return render(request, 'smarttour_app/trips/my_trips.html', context)


@login_required
def trip_detail(request, pk):
    trip = get_object_or_404(Trip, pk=pk, user=request.user)
    trip_places = trip.selected_places.all().order_by('day_number', 'order')
    trip_restaurants = trip.selected_restaurants.all()

    days = {}
    for tp in trip_places:
        if tp.day_number not in days:
            days[tp.day_number] = []
        days[tp.day_number].append(tp)

    sorted_days = sorted(days.items())

    context = {
        'trip': trip,
        'days': sorted_days,
        'trip_restaurants': trip_restaurants,
    }
    return render(request, 'smarttour_app/trips/trip_detail.html', context)


@login_required
def delete_trip(request, pk):
    trip = get_object_or_404(Trip, pk=pk, user=request.user)
    if request.method == 'POST':
        trip.delete()
        messages.success(request, 'Your trip has been deleted.')
        return redirect('my_trips')
    context = {'trip': trip}
    return render(request, 'smarttour_app/trips/delete_trip.html', context)


@login_required
def optimize_trip(request):
    trip_data = request.session.get('trip_data')
    prefs = request.session.get('trip_prefs')
    if not trip_data or not prefs:
        messages.error(request, 'No trip data found. Please plan a trip first.')
        return redirect('plan_trip')

    destination = get_object_or_404(Destination, id=trip_data['destination_id'])

    places = list(TouristPlace.objects.filter(id__in=trip_data.get('place_ids', [])))
    hotel = Hotel.objects.get(id=trip_data['hotel_id']) if trip_data.get('hotel_id') else None
    restaurants = list(Restaurant.objects.filter(id__in=trip_data.get('restaurant_ids', [])))
    transport_cost = float(trip_data['transport_cost'])

    result = optimize_budget(
        destination, prefs, trip_data['budget_data'], hotel,
        restaurants, transport_cost, places,
        prefs.get('days', 4), prefs.get('travelers', 2)
    )

    trip_data['hotel_id'] = result['new_hotel'].id if result['new_hotel'] else None
    trip_data['place_ids'] = [p.id for p in result['new_places']]
    trip_data['budget_data'] = result['new_budget']
    request.session['trip_data'] = trip_data

    itinerary = generate_itinerary(result['new_places'], int(prefs.get('days', 4)))

    context = {
        'destination': destination,
        'itinerary': itinerary,
        'selected_hotel': result['new_hotel'],
        'selected_restaurants': result['new_restaurants'],
        'selected_places': result['new_places'],
        'budget_data': result['new_budget'],
        'car_cost_data': trip_data.get('car_cost_data'),
        'changes': result['changes'],
        'transport_type': trip_data['transport_type'],
        'transport_type_display': trip_data.get(
            'transport_type_display',
            dict(Trip.TRANSPORT_TYPES).get(trip_data['transport_type'], trip_data['transport_type'].title()),
        ),
        'transport_cost': float(trip_data['transport_cost']),
        'transport_reason': trip_data.get('transport_reason', ''),
        'prefs': prefs,
        'optimized': True,
    }
    return render(request, 'smarttour_app/trips/itinerary.html', context)


@login_required
def download_trip_pdf(request, pk):
    trip = get_object_or_404(Trip, pk=pk, user=request.user)
    trip_places = trip.selected_places.all().order_by('day_number', 'order')
    trip_restaurants = trip.selected_restaurants.all()
    return generate_trip_pdf(trip, trip_places, trip_restaurants)



@login_required
def review_list(request):
    reviews = Review.objects.filter(user=request.user)
    context = {'reviews': reviews}
    return render(request, 'smarttour_app/reviews/reviews.html', context)


@login_required
def review_trip(request, trip_id):
    trip = get_object_or_404(Trip, pk=trip_id, user=request.user)

    existing = Review.objects.filter(user=request.user, trip=trip).first()
    if existing and request.method == 'GET':
        messages.info(request, 'You have already reviewed this trip. You can edit your review.')
        form = ReviewForm(initial={
            'rating': existing.rating,
            'comment': existing.comment,
            'recommendation_helpful': existing.recommendation_helpful,
            'itinerary_rating': existing.itinerary_rating,
            'would_use_again': existing.would_use_again,
        })
        return render(request, 'smarttour_app/reviews/review_form.html', {'form': form, 'trip': trip, 'existing': existing})

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            try:
                if existing:
                    existing.rating = form.cleaned_data['rating']
                    existing.comment = form.cleaned_data['comment']
                    existing.recommendation_helpful = form.cleaned_data.get('recommendation_helpful')
                    existing.itinerary_rating = form.cleaned_data.get('itinerary_rating')
                    existing.would_use_again = form.cleaned_data.get('would_use_again', False)
                    existing.save()
                    messages.success(request, 'Your review has been updated.')
                else:
                    Review.objects.create(
                        user=request.user,
                        trip=trip,
                        rating=form.cleaned_data['rating'],
                        comment=form.cleaned_data['comment'],
                        recommendation_helpful=form.cleaned_data.get('recommendation_helpful'),
                        itinerary_rating=form.cleaned_data.get('itinerary_rating'),
                        would_use_again=form.cleaned_data.get('would_use_again', False),
                    )
                    messages.success(request, 'Thank you for your review!')
                return redirect('my_trips')
            except IntegrityError:
                messages.error(request, 'You have already reviewed this trip.')
                return redirect('my_trips')
    else:
        form = ReviewForm()

    return render(request, 'smarttour_app/reviews/review_form.html', {'form': form, 'trip': trip})
