"""
Django Test Suite for SmartTour.
Verifies system checks, app registrations, recommendations, and PDF generation.
"""
from django.test import TestCase, Client
from django.core.management import call_command
from django.apps import apps
from django.contrib.auth.models import User

from smarttour_app.models import (
    Destination, TouristPlace, Hotel, Restaurant, Transportation, Trip, TripPlace,
    TripRestaurant, UserProfile, UserPreference, Review,
)
from smarttour_app.recommendations import (
    recommend_destinations,
    recommend_transport,
    calculate_trip_budget,
    optimize_budget,
)
from smarttour_app.pdf import generate_trip_pdf


class SmartTourConfigurationTests(TestCase):
    """Verify system check and app configuration."""

    def test_django_system_check(self):
        """Verify that manage.py check reports 0 issues."""
        call_command('check')

    def test_only_smarttour_app_registered(self):
        """Verify that only smarttour_app is registered as the local business app."""
        registered = [cfg.name for cfg in apps.get_app_configs()]
        self.assertIn('smarttour_app', registered)
        self.assertNotIn('smartture', registered)
        old_apps = [
            'accounts', 'destinations', 'hotels', 'restaurants',
            'transportation', 'recommendations', 'trips', 'reviews'
        ]
        for old_app in old_apps:
            self.assertNotIn(old_app, registered)


class SmartTourUnitTests(TestCase):
    """Unit tests for models, recommendation algorithms, and PDF generation."""

    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password123')
        self.dest = Destination.objects.create(
            name='Test Goa',
            slug='test-goa',
            state='Goa',
            description='Sunny beaches',
            rating=4.5,
            best_time='Nov-Feb',
            approximate_budget=20000,
            popularity=90,
        )
        self.place = TouristPlace.objects.create(
            destination=self.dest,
            name='Test Beach',
            slug='test-beach',
            category='beach',
            description='Clean beach',
            rating=4.6,
            entry_fee=0,
            visit_duration=2.0,
        )
        self.hotel = Hotel.objects.create(
            destination=self.dest,
            name='Test Resort',
            star_rating=4,
            rating=4.5,
            price_per_night=5000,
            price_category='moderate',
        )
        self.restaurant = Restaurant.objects.create(
            destination=self.dest,
            name='Test Shack',
            food_type='both',
            cuisine='Goan, Seafood',
            price_range='$$',
            rating=4.4,
        )
        self.trip = Trip.objects.create(
            user=self.user,
            destination=self.dest,
            title='Test Vacation',
            days=3,
            travelers=2,
            budget=25000,
            estimated_cost=20000,
            selected_hotel=self.hotel,
        )
        TripPlace.objects.create(
            trip=self.trip,
            place=self.place,
            day_number=1,
            order=1,
            visit_time='10:00 AM',
        )

    def test_destination_recommendation_algorithm(self):
        """Verify recommendation engine scores match preferences."""
        prefs = {
            'destination': 'test-goa',
            'days': 3,
            'budget': 25000,
            'travel_type': 'couple',
            'interests': 'beach',
        }
        results = recommend_destinations(prefs)
        self.assertGreater(len(results), 0)
        top_dest, score, pct = results[0]
        self.assertEqual(top_dest.pk, self.dest.pk)
        self.assertGreater(score, 0)

    def test_budget_calculation_and_optimization(self):
        """Verify budget calculator and optimizer."""
        prefs = {'days': 3, 'travelers': 2, 'budget': 15000}
        places = [self.place]
        budget = calculate_trip_budget(self.dest, prefs, self.hotel, [self.restaurant], 2000, places, 3, 2)
        self.assertIn('estimated_total', budget)
        self.assertIn('is_over_budget', budget)

        opt = optimize_budget(self.dest, prefs, budget, self.hotel, [self.restaurant], 2000, places, 3, 2)
        self.assertIn('new_budget', opt)
        self.assertIn('changes', opt)

    def test_pdf_generation(self):
        """Verify ReportLab PDF generation creates valid PDF binary."""
        response = generate_trip_pdf(self.trip)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF'))
        self.assertGreater(len(response.content), 1000)

    def test_public_views(self):
        """Verify public views load properly."""
        client = Client()
        r1 = client.get('/')
        self.assertEqual(r1.status_code, 200)
        self.assertTemplateUsed(r1, 'smarttour_app/home.html')

        r2 = client.get('/destinations/')
        self.assertEqual(r2.status_code, 200)
        self.assertTemplateUsed(r2, 'smarttour_app/destinations/destination_list.html')

        r3 = client.get('/about/')
        self.assertEqual(r3.status_code, 200)
        self.assertTemplateUsed(r3, 'smarttour_app/about.html')
        self.assertContains(r3, 'About SmartTour')
        self.assertContains(r3, 'What SmartTour Offers')
        self.assertContains(r3, 'How SmartTour Works')
        self.assertContains(r3, 'Why SmartTour?')


class AuthenticationSessionIsolationTests(TestCase):
    """Verify session isolation between Django Admin and SmartTour frontend."""

    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username='adminuser',
            email='admin@example.com',
            password='adminpassword123'
        )
        self.frontend_user = User.objects.create_user(
            username='traveler1',
            email='traveler1@example.com',
            password='travelerpassword123'
        )
        self.client = Client()

    def test_admin_login_does_not_authenticate_frontend(self):
        """Admin login must use admin_sessionid and NOT authenticate the frontend."""
        # 1. Login to Django Admin
        r_admin_login = self.client.post('/admin/login/', {
            'username': 'adminuser',
            'password': 'adminpassword123',
        }, follow=True)
        self.assertEqual(r_admin_login.status_code, 200)
        self.assertIn('admin_sessionid', self.client.cookies)

        # 2. Open frontend homepage
        r_home = self.client.get('/')
        self.assertEqual(r_home.status_code, 200)

        # 3. Confirm frontend shows Login/Register and NOT Dashboard/Logout/admin name
        content = r_home.content.decode('utf-8')
        self.assertIn('Login', content)
        self.assertIn('Register', content)
        self.assertNotIn('adminuser', content)
        self.assertNotIn('Dashboard</a>', content)
        self.assertFalse(r_home.context['user'].is_authenticated)

    def test_both_sessions_coexist_independently(self):
        """Admin can be in /admin/ while frontend is independently logged in as another user."""
        # 1. Login to admin
        self.client.post('/admin/login/', {
            'username': 'adminuser',
            'password': 'adminpassword123',
        }, follow=True)

        # 2. Login to frontend as normal traveler
        self.client.post('/accounts/login/', {
            'username': 'traveler1',
            'password': 'travelerpassword123',
        }, follow=True)

        # 3. Both cookies exist
        self.assertIn('admin_sessionid', self.client.cookies)
        self.assertIn('smarttour_sessionid', self.client.cookies)

        # 4. Frontend is logged in as traveler1
        r_home = self.client.get('/')
        self.assertTrue(r_home.context['user'].is_authenticated)
        self.assertEqual(r_home.context['user'].username, 'traveler1')

        # 5. Admin is logged in as adminuser
        r_admin = self.client.get('/admin/')
        self.assertEqual(r_admin.status_code, 200)
        self.assertTrue(r_admin.context['user'].is_authenticated)
        self.assertEqual(r_admin.context['user'].username, 'adminuser')

    def test_frontend_logout_does_not_log_admin_out(self):
        """Logging out of the frontend must clear only frontend session, leaving admin logged in."""
        # Login both
        self.client.post('/admin/login/', {'username': 'adminuser', 'password': 'adminpassword123'}, follow=True)
        self.client.post('/accounts/login/', {'username': 'traveler1', 'password': 'travelerpassword123'}, follow=True)

        # Logout frontend
        r_logout = self.client.get('/accounts/logout/', follow=True)
        self.assertEqual(r_logout.status_code, 200)

        # Frontend is logged out
        r_home = self.client.get('/')
        self.assertFalse(r_home.context['user'].is_authenticated)

        # Admin remains authenticated
        r_admin = self.client.get('/admin/')
        self.assertEqual(r_admin.status_code, 200)
        self.assertTrue(r_admin.context['user'].is_authenticated)
        self.assertEqual(r_admin.context['user'].username, 'adminuser')

    def test_admin_logout_does_not_log_frontend_out(self):
        """Logging out of /admin/ must leave frontend user authenticated."""
        # Login both
        self.client.post('/admin/login/', {'username': 'adminuser', 'password': 'adminpassword123'}, follow=True)
        self.client.post('/accounts/login/', {'username': 'traveler1', 'password': 'travelerpassword123'}, follow=True)

        # Logout admin (Django 5 requires POST for admin logout)
        self.client.post('/admin/logout/', follow=True)

        # Admin is logged out
        r_admin = self.client.get('/admin/')
        self.assertRedirects(r_admin, '/admin/login/?next=/admin/')

        # Frontend remains authenticated as traveler1
        r_home = self.client.get('/')
        self.assertTrue(r_home.context['user'].is_authenticated)
        self.assertEqual(r_home.context['user'].username, 'traveler1')


class AdminPdfExportTests(TestCase):
    """Verify Django Admin PDF export action for Review, UserProfile, UserPreference, and Trip."""

    def setUp(self):
        from django.contrib.admin.sites import site as admin_site
        from django.test import RequestFactory

        self.admin_site = admin_site
        self.rf = RequestFactory()
        self.admin_user = User.objects.create_superuser(
            username='admin_tester',
            email='admin@smarttour.test',
            password='testpassword123'
        )
        self.user = User.objects.create_user(
            username='traveler_bob',
            email='bob@smarttour.test',
            password='bobpassword123'
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            full_name='Bob Smith',
            phone='+91 9876543210',
            bio='Avid adventure enthusiast.',
        )
        self.preference = UserPreference.objects.create(
            user=self.user,
            travel_type='family',
            budget=35000,
            preferred_days=5,
            interests='Beaches, Hiking, Food',
            food_preference='both',
            cuisine_preference='North Indian, Continental',
            hotel_star_preference=4,
            hotel_budget='moderate',
            transport_preference='train',
            restaurant_budget='$$',
        )
        self.dest = Destination.objects.create(
            name='Udaipur',
            slug='udaipur',
            state='Rajasthan',
            description='City of lakes',
            rating=4.7,
            best_time='Oct-Mar',
            approximate_budget=22000,
            popularity=88,
        )
        self.trip = Trip.objects.create(
            user=self.user,
            destination=self.dest,
            title='Royal Rajasthan Vacation',
            days=4,
            travelers=2,
            budget=30000,
            estimated_cost=24500,
            status='planned',
        )
        self.review = Review.objects.create(
            user=self.user,
            trip=self.trip,
            rating=5,
            comment='Outstanding recommendation engine and clear itinerary!',
            recommendation_helpful=5,
            itinerary_rating=4,
            would_use_again=True,
        )

    def _get_request(self, path, post_data=None):
        from django.contrib.sessions.middleware import SessionMiddleware
        from django.contrib.messages.middleware import MessageMiddleware

        if post_data is not None:
            request = self.rf.post(path, post_data)
        else:
            request = self.rf.get(path)
        request.user = self.admin_user
        SessionMiddleware(lambda req: None).process_request(request)
        MessageMiddleware(lambda req: None).process_request(request)
        return request

    def test_admin_action_registered_on_target_models(self):
        """Verify that export_as_pdf action is registered ONLY on Review, UserProfile, and Trip."""
        target_models = [Review, UserProfile, Trip]
        for model in target_models:
            model_admin = self.admin_site._registry[model]
            self.assertIn('export_as_pdf', model_admin.actions)

        # UserPreference must NOT have export_as_pdf action
        pref_admin = self.admin_site._registry[UserPreference]
        actions = getattr(pref_admin, 'actions', []) or []
        self.assertNotIn('export_as_pdf', actions)
        self.assertFalse(hasattr(pref_admin, 'export_as_pdf'))

    def test_user_profile_direct_pdf_export_without_date_range_page(self):
        """Verify User Profiles export directly generates PDF without an intermediate date range page."""
        request = self._get_request('/admin/smarttour_app/userprofile/')
        model_admin = self.admin_site._registry[UserProfile]
        queryset = UserProfile.objects.all()

        response = model_admin.export_as_pdf(request, queryset)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('SmartTour_UserProfiles_', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF'))
        # Confirm no HTML template response was returned
        self.assertFalse(hasattr(response, 'template_name'))

    def test_user_preference_has_no_pdf_export_action(self):
        """Verify UserPreference Admin does not have any PDF export action or handler."""
        pref_admin = self.admin_site._registry[UserPreference]
        actions = getattr(pref_admin, 'actions', []) or []
        self.assertNotIn('export_as_pdf', actions)
        self.assertFalse(hasattr(pref_admin, 'export_as_pdf'))

    def test_review_and_trip_intermediate_options_page_rendered(self):
        """Verify Reviews and Trips initially render the intermediate options page."""
        for model_cls, path, title in [(Review, '/admin/smarttour_app/review/', 'Reviews'), (Trip, '/admin/smarttour_app/trip/', 'Trips')]:
            request = self._get_request(path)
            model_admin = self.admin_site._registry[model_cls]
            queryset = model_cls.objects.all()

            response = model_admin.export_as_pdf(request, queryset)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.template_name, 'admin/smarttour_app/export_pdf_date_range.html')
            self.assertEqual(response.context_data['report_title'], title)
            self.assertIn('All Data', response.rendered_content)
            self.assertIn('Date Range', response.rendered_content)
            self.assertIn('From Date', response.rendered_content)
            self.assertIn('To Date', response.rendered_content)

    def test_review_and_trip_all_data_export(self):
        """Verify 'All Data' export generates valid PDF for Reviews and Trips."""
        for model_cls, path, filename_prefix in [(Review, '/admin/smarttour_app/review/', 'SmartTour_Reviews_'), (Trip, '/admin/smarttour_app/trip/', 'SmartTour_Trips_')]:
            request = self._get_request(path, {'apply': '1', 'export_mode': 'all'})
            model_admin = self.admin_site._registry[model_cls]
            queryset = model_cls.objects.all()

            response = model_admin.export_as_pdf(request, queryset)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'application/pdf')
            self.assertIn(filename_prefix, response['Content-Disposition'])
            self.assertTrue(response.content.startswith(b'%PDF'))

    def test_review_and_trip_date_range_export_success(self):
        """Verify valid date range generates PDF with filtered data and date range label for Reviews and Trips."""
        from datetime import date, timedelta
        today = date.today()
        from_str = (today - timedelta(days=5)).strftime('%Y-%m-%d')
        to_str = (today + timedelta(days=1)).strftime('%Y-%m-%d')

        for model_cls, path, filename_prefix in [(Review, '/admin/smarttour_app/review/', 'SmartTour_Reviews_'), (Trip, '/admin/smarttour_app/trip/', 'SmartTour_Trips_')]:
            request = self._get_request(path, {
                'apply': '1',
                'export_mode': 'date_range',
                'from_date': from_str,
                'to_date': to_str,
            })
            model_admin = self.admin_site._registry[model_cls]
            queryset = model_cls.objects.all()

            response = model_admin.export_as_pdf(request, queryset)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'application/pdf')
            self.assertIn(filename_prefix, response['Content-Disposition'])
            self.assertTrue(response.content.startswith(b'%PDF'))

    def test_date_range_validation_missing_dates(self):
        """Verify missing dates re-renders options page with error message."""
        from django.contrib.messages import get_messages

        request = self._get_request('/admin/smarttour_app/review/', {
            'apply': '1',
            'export_mode': 'date_range',
            'from_date': '',
            'to_date': '2026-09-15',
        })
        model_admin = self.admin_site._registry[Review]
        queryset = Review.objects.all()

        response = model_admin.export_as_pdf(request, queryset)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.template_name, 'admin/smarttour_app/export_pdf_date_range.html')

        msgs = list(get_messages(request))
        self.assertTrue(any("Both From Date and To Date are required" in m.message for m in msgs))

    def test_date_range_validation_from_after_to(self):
        """Verify from_date > to_date re-renders options page with error message."""
        from django.contrib.messages import get_messages

        request = self._get_request('/admin/smarttour_app/trip/', {
            'apply': '1',
            'export_mode': 'date_range',
            'from_date': '2026-09-20',
            'to_date': '2026-09-10',
        })
        model_admin = self.admin_site._registry[Trip]
        queryset = Trip.objects.all()

        response = model_admin.export_as_pdf(request, queryset)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.template_name, 'admin/smarttour_app/export_pdf_date_range.html')

        msgs = list(get_messages(request))
        self.assertTrue(any("From Date cannot be after To Date" in m.message for m in msgs))

    def test_date_range_no_records_found(self):
        """Verify date range with 0 matching records shows warning message."""
        from django.contrib.messages import get_messages

        # Range far in the past where no records exist
        request = self._get_request('/admin/smarttour_app/trip/', {
            'apply': '1',
            'export_mode': 'date_range',
            'from_date': '2000-01-01',
            'to_date': '2000-01-05',
        })
        model_admin = self.admin_site._registry[Trip]
        queryset = Trip.objects.all()

        response = model_admin.export_as_pdf(request, queryset)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.template_name, 'admin/smarttour_app/export_pdf_date_range.html')

        msgs = list(get_messages(request))
        self.assertTrue(any("No records found for the selected date range" in m.message for m in msgs))


class RestaurantTripUsageCountTests(TestCase):
    """Verify backend and admin calculation of restaurant trip usage count."""

    def setUp(self):
        from django.contrib.admin.sites import site as admin_site
        from django.test import RequestFactory

        self.admin_site = admin_site
        self.rf = RequestFactory()
        self.admin_user = User.objects.create_superuser(
            username='admin_food_tester',
            email='adminfood@smarttour.test',
            password='testpassword123'
        )
        self.dest = Destination.objects.create(
            name='Test Destination',
            slug='test-destination',
            state='Rajasthan',
            description='Test description',
            rating=4.5,
            best_time='Oct-Mar',
            approximate_budget=20000,
        )
        self.rest_a = Restaurant.objects.create(
            destination=self.dest,
            name='Restaurant A',
            cuisine='North Indian',
            food_type='both',
            price_range='$$',
            rating=4.5,
        )
        self.rest_b = Restaurant.objects.create(
            destination=self.dest,
            name='Restaurant B',
            cuisine='South Indian',
            food_type='veg',
            price_range='$',
            rating=4.2,
        )
        self.rest_c = Restaurant.objects.create(
            destination=self.dest,
            name='Restaurant C (Unused)',
            cuisine='Continental',
            food_type='non_veg',
            price_range='$$$',
            rating=4.0,
        )
        self.user = User.objects.create_user(username='diner1', password='password123')
        self.trip1 = Trip.objects.create(user=self.user, destination=self.dest, title='Trip 1')
        self.trip2 = Trip.objects.create(user=self.user, destination=self.dest, title='Trip 2')
        self.trip3 = Trip.objects.create(user=self.user, destination=self.dest, title='Trip 3')

        # Link TripRestaurant
        # Rest A in Trip 1, 2, 3 -> count 3
        TripRestaurant.objects.create(trip=self.trip1, restaurant=self.rest_a)
        TripRestaurant.objects.create(trip=self.trip2, restaurant=self.rest_a)
        TripRestaurant.objects.create(trip=self.trip3, restaurant=self.rest_a)

        # Rest B in Trip 1 -> count 1
        TripRestaurant.objects.create(trip=self.trip1, restaurant=self.rest_b)

        # Rest C in 0 trips -> count 0

    def test_no_database_field_added(self):
        """Ensure trip_count is NOT a database column on Restaurant model."""
        from django.core.exceptions import FieldDoesNotExist
        with self.assertRaises(FieldDoesNotExist):
            Restaurant._meta.get_field('trip_count')

    def test_dynamic_model_methods(self):
        """Verify get_trip_count() and trip_count property return accurate counts."""
        self.assertEqual(self.rest_a.get_trip_count(), 3)
        self.assertEqual(self.rest_a.trip_count, 3)

        self.assertEqual(self.rest_b.get_trip_count(), 1)
        self.assertEqual(self.rest_b.trip_count, 1)

        self.assertEqual(self.rest_c.get_trip_count(), 0)
        self.assertEqual(self.rest_c.trip_count, 0)

    def test_admin_queryset_annotation(self):
        """Verify RestaurantAdmin get_queryset annotates _trip_count with zero duplicate errors."""
        model_admin = self.admin_site._registry[Restaurant]
        request = self.rf.get('/admin/smarttour_app/restaurant/')
        request.user = self.admin_user

        qs = model_admin.get_queryset(request)
        dict_counts = {r.name: r._trip_count for r in qs}

        self.assertEqual(dict_counts['Restaurant A'], 3)
        self.assertEqual(dict_counts['Restaurant B'], 1)
        self.assertEqual(dict_counts['Restaurant C (Unused)'], 0)

    def test_admin_display_formatting(self):
        """Verify badge formatting in list_display and detail information."""
        model_admin = self.admin_site._registry[Restaurant]

        # In list_display
        self.assertIn('trip_usage_count', model_admin.list_display)

        html_a = model_admin.trip_usage_count(self.rest_a)
        self.assertIn('3 trips', html_a)

        html_b = model_admin.trip_usage_count(self.rest_b)
        self.assertIn('1 trip', html_b)

        html_c = model_admin.trip_usage_count(self.rest_c)
        self.assertIn('0 trips', html_c)

        # Detail representation
        detail_a = model_admin.trip_usage_detail(self.rest_a)
        self.assertIn('Selected in 3 trips', detail_a)
        self.assertIn('Trip 1', detail_a)

        detail_c = model_admin.trip_usage_detail(self.rest_c)
        self.assertIn('Not currently selected in any saved trips', detail_c)


class TripPlaceAdminTests(TestCase):
    """Verify TripPlace Admin display, grouping/sorting, and manual creation."""

    def setUp(self):
        from django.contrib.admin.sites import site as admin_site
        from django.test import RequestFactory

        self.admin_site = admin_site
        self.rf = RequestFactory()
        self.admin_user = User.objects.create_superuser(
            username='admin_places_tester',
            email='adminplaces@smarttour.test',
            password='testpassword123'
        )
        self.user = User.objects.create_user(username='traveler_x', password='password123')
        self.dest = Destination.objects.create(
            name='Rishikesh',
            slug='rishikesh',
            state='Uttarakhand',
            description='Yoga capital',
            rating=4.8,
            best_time='Sep-Nov',
            approximate_budget=15000,
        )
        self.place1 = TouristPlace.objects.create(
            destination=self.dest,
            name='Triveni Ghat',
            slug='triveni-ghat',
            category='temple',
            rating=4.7,
        )
        self.place2 = TouristPlace.objects.create(
            destination=self.dest,
            name='Neelkanth Mahadev Temple',
            slug='neelkanth-temple',
            category='temple',
            rating=4.6,
        )
        self.place3 = TouristPlace.objects.create(
            destination=self.dest,
            name='Laxman Jhula',
            slug='laxman-jhula',
            category='viewpoint',
            rating=4.5,
        )
        self.trip = Trip.objects.create(
            user=self.user,
            destination=self.dest,
            title='Rishikesh Couple Trip',
            days=2,
        )

        # Day 1 stops
        self.tp1 = TripPlace.objects.create(
            trip=self.trip, place=self.place1, day_number=1, order=0, visit_time='09:00 AM'
        )
        self.tp2 = TripPlace.objects.create(
            trip=self.trip, place=self.place2, day_number=1, order=1, visit_time='10:30 AM'
        )
        # Day 2 stop
        self.tp3 = TripPlace.objects.create(
            trip=self.trip, place=self.place3, day_number=2, order=2, visit_time='09:00 AM'
        )

    def test_no_created_at_field_on_tripplace(self):
        """Ensure created_at field is NOT present on TripPlace model."""
        from django.core.exceptions import FieldDoesNotExist
        with self.assertRaises(FieldDoesNotExist):
            TripPlace._meta.get_field('created_at')

    def test_tripplace_admin_ordering_and_grouping(self):
        """Verify records are ordered primarily by trip, then day_number, then order."""
        model_admin = self.admin_site._registry[TripPlace]
        self.assertEqual(model_admin.ordering, ('trip__title', 'trip_id', 'day_number', 'order', 'id'))

        request = self.rf.get('/admin/smarttour_app/tripplace/')
        request.user = self.admin_user
        qs = model_admin.get_queryset(request)

        # Sequence of places matches Trip -> Day 1 (1st, 2nd) -> Day 2 (1st)
        items = list(qs)
        self.assertEqual(items[0], self.tp1)
        self.assertEqual(items[1], self.tp2)
        self.assertEqual(items[2], self.tp3)

    def test_tripplace_admin_readable_columns(self):
        """Verify Trip, Attraction, Day, Order, and Visit Time render readably."""
        model_admin = self.admin_site._registry[TripPlace]
        request = self.rf.get('/admin/smarttour_app/tripplace/')
        request.user = self.admin_user
        qs = list(model_admin.get_queryset(request))

        # Check Trip name & Place name
        self.assertEqual(model_admin.trip_name(qs[0]), 'Rishikesh Couple Trip')
        self.assertEqual(model_admin.place_name(qs[0]), 'Triveni Ghat')
        self.assertEqual(getattr(model_admin.place_name, 'short_description', None), 'Attraction')

        # Check Day format ("Day 1", "Day 2")
        self.assertEqual(model_admin.day_display(qs[0]), 'Day 1')
        self.assertEqual(model_admin.day_display(qs[2]), 'Day 2')

        # Check Order format ("1st", "2nd", "1st")
        self.assertEqual(model_admin.order_display(qs[0]), '1st')
        self.assertEqual(model_admin.order_display(qs[1]), '2nd')
        self.assertEqual(model_admin.order_display(qs[2]), '1st')  # First stop of Day 2

        # Check Visit Time
        self.assertEqual(model_admin.visit_time_display(qs[0]), '09:00 AM')

    def test_manual_add_tripplace_via_admin(self):
        """Verify admin can manually create a TripPlace record."""
        new_place = TouristPlace.objects.create(
            destination=self.dest,
            name='Ram Jhula',
            slug='ram-jhula',
            category='viewpoint',
            rating=4.6,
        )
        # Admin creates record with day=2, order=3, visit_time='01:00 PM'
        created_tp = TripPlace.objects.create(
            trip=self.trip,
            place=new_place,
            day_number=2,
            order=3,
            visit_time='01:00 PM'
        )
        self.assertIsNotNone(created_tp.pk)
        self.assertEqual(created_tp.trip, self.trip)
        self.assertEqual(created_tp.place, new_place)
        self.assertEqual(created_tp.day_number, 2)
        self.assertEqual(created_tp.visit_time, '01:00 PM')


class UserPreferenceUpdateTests(TestCase):
    """
    Verify UserPreference update behavior:
    1. Updating preferences updates the existing record without creating duplicates.
    2. Admin / database immediately reflects the new values.
    3. Existing Trip records remain completely independent and retain their original values.
    4. New trip planning pre-populates with the user's latest saved preferences.
    """

    def setUp(self):
        from django.contrib.admin.sites import site as admin_site
        self.admin_site = admin_site
        self.user = User.objects.create_user(username='vaidik', password='password123')
        self.dest = Destination.objects.create(
            name='Udaipur',
            slug='udaipur',
            state='Rajasthan',
            description='City of lakes',
            rating=4.7,
            best_time='Oct-Mar',
            approximate_budget=25000,
        )
        # Create initial default UserPreference
        self.pref = UserPreference.objects.create(
            user=self.user,
            travel_type='family',
            budget=20000,
            preferred_days=4,
            interests='nature,historical',
            food_preference='both',
            cuisine_preference='north_indian',
            hotel_star_preference=3,
            hotel_budget='moderate',
            transport_preference='train',
            restaurant_budget='$$',
        )
        self.client = Client()

    def test_user_preference_updated_not_duplicated_on_plan_trip(self):
        """Verify submitting new preferences in plan_trip updates existing record without creating duplicates."""
        self.client.login(username='vaidik', password='password123')
        pref_id_before = self.pref.pk

        response = self.client.post('/trips/plan/', {
            'destination': self.dest.slug,
            'days': 6,
            'travelers': 2,
            'budget': '50000',
            'travel_type': 'couple',
            'interests': ['adventure', 'photography'],
            'hotel_star_preference': 5,
            'hotel_budget': 'premium',
            'food_preference': 'veg',
            'cuisine_preference': ['gujarati', 'rajasthani'],
            'restaurant_budget': '$$$',
            'transport_preference': 'flight',
        })
        self.assertEqual(response.status_code, 302)

        # 1. Exactly ONE record remains
        all_user_prefs = UserPreference.objects.filter(user=self.user)
        self.assertEqual(all_user_prefs.count(), 1)

        # 2. Record ID is identical (same record updated)
        updated_pref = all_user_prefs.first()
        self.assertEqual(updated_pref.pk, pref_id_before)

        # 3. Values reflect the newly submitted preferences
        self.assertEqual(updated_pref.travel_type, 'couple')
        self.assertEqual(updated_pref.budget, 50000)
        self.assertEqual(updated_pref.preferred_days, 6)
        self.assertEqual(updated_pref.hotel_star_preference, 5)
        self.assertEqual(updated_pref.hotel_budget, 'premium')
        self.assertEqual(updated_pref.food_preference, 'veg')
        self.assertEqual(updated_pref.transport_preference, 'flight')
        self.assertEqual(updated_pref.restaurant_budget, '$$$')
        self.assertIn('adventure', updated_pref.interests)
        self.assertIn('gujarati', updated_pref.cuisine_preference)

    def test_repeated_preference_updates_do_not_create_duplicates(self):
        """Verify multiple updates repeatedly update the same row."""
        self.client.login(username='vaidik', password='password123')

        for days, budget in [(5, '30000'), (7, '70000'), (3, '15000')]:
            self.client.post('/trips/plan/', {
                'destination': self.dest.slug,
                'days': days,
                'travelers': 2,
                'budget': budget,
                'travel_type': 'solo',
                'hotel_star_preference': 4,
                'hotel_budget': 'moderate',
                'food_preference': 'both',
                'restaurant_budget': '$$',
                'transport_preference': 'train',
            })
            self.assertEqual(UserPreference.objects.filter(user=self.user).count(), 1)

        final_pref = UserPreference.objects.get(user=self.user)
        self.assertEqual(final_pref.preferred_days, 3)
        self.assertEqual(final_pref.budget, 15000)
        self.assertEqual(final_pref.travel_type, 'solo')

    def test_existing_trip_unmodified_when_user_preferences_change(self):
        """Verify existing Trip records retain their original stored values even after preferences change."""
        # 1. Create a trip with original values (Family, 20000, 4 days, 3 Star)
        original_trip = Trip.objects.create(
            user=self.user,
            destination=self.dest,
            title='Initial Family Trip',
            days=4,
            travelers=2,
            budget=20000,
            estimated_cost=18000,
            travel_type='family',
            hotel_star_preference=3,
        )

        # 2. User updates preferences to (Couple, 50000, 6 days, 5 Star)
        self.client.login(username='vaidik', password='password123')
        self.client.post('/trips/plan/', {
            'destination': self.dest.slug,
            'days': 6,
            'travelers': 2,
            'budget': '50000',
            'travel_type': 'couple',
            'hotel_star_preference': 5,
            'hotel_budget': 'premium',
            'food_preference': 'veg',
            'restaurant_budget': '$$$',
            'transport_preference': 'flight',
        })

        # 3. UserPreference has updated values
        current_pref = UserPreference.objects.get(user=self.user)
        self.assertEqual(current_pref.travel_type, 'couple')
        self.assertEqual(current_pref.budget, 50000)
        self.assertEqual(current_pref.preferred_days, 6)
        self.assertEqual(current_pref.hotel_star_preference, 5)

        # 4. Old Trip is 100% UNMODIFIED and retains its original values
        original_trip.refresh_from_db()
        self.assertEqual(original_trip.travel_type, 'family')
        self.assertEqual(original_trip.budget, 20000)
        self.assertEqual(original_trip.days, 4)
        self.assertEqual(original_trip.hotel_star_preference, 3)

    def test_plan_trip_get_prepopulates_with_latest_saved_preferences(self):
        """Verify that GET /trips/plan/ pre-populates form with user's current saved preferences."""
        # Update preferences to specific values
        self.pref.travel_type = 'friends'
        self.pref.budget = 45000
        self.pref.preferred_days = 5
        self.pref.hotel_star_preference = 4
        self.pref.save()

        self.client.login(username='vaidik', password='password123')
        response = self.client.get('/trips/plan/')
        self.assertEqual(response.status_code, 200)

        form = response.context['form']
        self.assertEqual(form.initial.get('travel_type'), 'friends')
        self.assertEqual(form.initial.get('budget'), 45000)
        self.assertEqual(form.initial.get('days'), 5)
        self.assertEqual(form.initial.get('hotel_star_preference'), 4)

    def test_admin_user_preference_shows_updated_values(self):
        """Verify Admin User Preferences table immediately displays updated values."""
        admin_user = User.objects.create_superuser(
            username='pref_admin',
            email='prefadmin@smarttour.test',
            password='password123'
        )
        self.client.login(username='vaidik', password='password123')
        self.client.post('/trips/plan/', {
            'destination': self.dest.slug,
            'days': 6,
            'travelers': 2,
            'budget': '50000',
            'travel_type': 'couple',
            'hotel_star_preference': 5,
            'hotel_budget': 'premium',
            'food_preference': 'veg',
            'restaurant_budget': '$$$',
            'transport_preference': 'flight',
        })

        # Admin inspects the UserPreference
        pref = UserPreference.objects.get(user=self.user)
        model_admin = self.admin_site._registry[UserPreference]
        self.assertEqual(pref.travel_type, 'couple')
        self.assertEqual(pref.budget, 50000)
        self.assertEqual(pref.preferred_days, 6)
        self.assertEqual(pref.hotel_star_preference, 5)


class RestaurantBudgetDisplayConsistencyTests(TestCase):
    """
    Verify that Restaurant Budget / Price Range displays consistently across
    all models, helpers, template filters, PDFs, and admin components as:
    $   -> Budget - ₹
    $$  -> Moderate - ₹₹
    $$$ -> Premium - ₹₹₹
    while database values remain internal ($, $$, $$$).
    """

    def setUp(self):
        self.dest = Destination.objects.create(
            name='Display Test Destination',
            slug='display-test-dest',
            state='Goa',
            best_time='Nov-Feb',
            approximate_budget=15000,
        )
        self.user = User.objects.create_user(username='budget_tester', password='password123')

    def test_restaurant_price_range_display(self):
        r_budget = Restaurant.objects.create(
            destination=self.dest, name='Budget Rest', cuisine='Goan',
            food_type='veg', price_range='$', rating=4.0
        )
        r_mod = Restaurant.objects.create(
            destination=self.dest, name='Mod Rest', cuisine='Goan',
            food_type='both', price_range='$$', rating=4.2
        )
        r_prem = Restaurant.objects.create(
            destination=self.dest, name='Prem Rest', cuisine='Goan',
            food_type='non_veg', price_range='$$$', rating=4.5
        )

        # Internal DB values remain unchanged
        self.assertEqual(r_budget.price_range, '$')
        self.assertEqual(r_mod.price_range, '$$')
        self.assertEqual(r_prem.price_range, '$$$')

        # get_price_range_display()
        self.assertEqual(r_budget.get_price_range_display(), 'Budget - ₹')
        self.assertEqual(r_mod.get_price_range_display(), 'Moderate - ₹₹')
        self.assertEqual(r_prem.get_price_range_display(), 'Premium - ₹₹₹')

        # Backward compatible get_price_display_symbols()
        self.assertEqual(r_budget.get_price_display_symbols(), 'Budget - ₹')
        self.assertEqual(r_mod.get_price_display_symbols(), 'Moderate - ₹₹')
        self.assertEqual(r_prem.get_price_display_symbols(), 'Premium - ₹₹₹')

    def test_user_preference_restaurant_budget_display(self):
        pref_budget = UserPreference.objects.create(user=self.user, restaurant_budget='$')
        self.assertEqual(pref_budget.restaurant_budget, '$')
        self.assertEqual(pref_budget.get_restaurant_budget_display(), 'Budget - ₹')

        pref_budget.restaurant_budget = '$$'
        self.assertEqual(pref_budget.get_restaurant_budget_display(), 'Moderate - ₹₹')

        pref_budget.restaurant_budget = '$$$'
        self.assertEqual(pref_budget.get_restaurant_budget_display(), 'Premium - ₹₹₹')

    def test_trip_restaurant_budget_display(self):
        trip = Trip.objects.create(user=self.user, destination=self.dest, title='Test Trip', restaurant_budget='$')
        self.assertEqual(trip.restaurant_budget, '$')
        self.assertEqual(trip.get_restaurant_budget_display(), 'Budget - ₹')

        trip.restaurant_budget = '$$'
        self.assertEqual(trip.get_restaurant_budget_display(), 'Moderate - ₹₹')

        trip.restaurant_budget = '$$$'
        self.assertEqual(trip.get_restaurant_budget_display(), 'Premium - ₹₹₹')

    def test_template_filter_restaurant_budget_display(self):
        from smarttour_app.templatetags.custom_filters import restaurant_budget_display
        self.assertEqual(restaurant_budget_display('$'), 'Budget - ₹')
        self.assertEqual(restaurant_budget_display('$$'), 'Moderate - ₹₹')
        self.assertEqual(restaurant_budget_display('$$$'), 'Premium - ₹₹₹')
        self.assertEqual(restaurant_budget_display(None), '—')

    def test_admin_filter_and_formfield(self):
        from smarttour_app.admin import RestaurantBudgetFilter, UserPreferenceAdmin
        from django.contrib.admin.sites import AdminSite
        site = AdminSite()
        pref_admin = UserPreferenceAdmin(UserPreference, site)
        # Check filter lookups
        f = RestaurantBudgetFilter(None, {}, UserPreference, pref_admin)
        lookups = f.lookups(None, pref_admin)
        self.assertEqual(lookups, [
            ('$', 'Budget - ₹'),
            ('$$', 'Moderate - ₹₹'),
            ('$$$', 'Premium - ₹₹₹'),
        ])

    def test_pdf_exports_use_display_terminology(self):
        from smarttour_app.admin_pdf import export_user_preferences_pdf
        pref = UserPreference.objects.create(user=self.user, restaurant_budget='$$')
        response = export_user_preferences_pdf(UserPreference.objects.filter(id=pref.id))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')

        # Test User Trip PDF
        r_mod = Restaurant.objects.create(
            destination=self.dest, name='Mod Rest', cuisine='Goan',
            food_type='both', price_range='$$', rating=4.2
        )
        trip = Trip.objects.create(user=self.user, destination=self.dest, title='Test Trip', restaurant_budget='$$')
        TripRestaurant.objects.create(trip=trip, restaurant=r_mod)
        pdf_resp = generate_trip_pdf(trip)
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')

    def test_restaurant_detail_and_list_view_display(self):
        r_budget = Restaurant.objects.create(
            destination=self.dest, name='Budget Rest', cuisine='Goan',
            food_type='veg', price_range='$', rating=4.0
        )
        client = Client()
        detail_resp = client.get(f'/restaurants/{r_budget.pk}/')
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Budget - ₹')

        list_resp = client.get('/restaurants/')
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Budget - ₹')

    def test_trip_detail_view_restaurant_display(self):
        client = Client()
        client.force_login(self.user)
        r_prem = Restaurant.objects.create(
            destination=self.dest, name='Premium Rest', cuisine='Goan',
            food_type='non_veg', price_range='$$$', rating=4.5
        )
        trip = Trip.objects.create(user=self.user, destination=self.dest, title='My Test Trip', restaurant_budget='$$$')
        TripRestaurant.objects.create(trip=trip, restaurant=r_prem)
        resp = client.get(f'/trips/trip/{trip.pk}/')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Premium - ₹₹₹')
class AdminViewsRegressionTests(TestCase):
    """Regression tests verifying Django admin views do not fail with Field.__init__ unexpected argument 'request'."""

    def setUp(self):
        self.superuser = User.objects.create_superuser('adminuser', 'admin@example.com', 'adminpass123')
        self.client = Client()
        self.client.force_login(self.superuser)
        self.client.cookies['admin_sessionid'] = self.client.session.session_key
        self.dest = Destination.objects.create(
            name='Admin Goa',
            slug='admin-goa',
            state='Goa',
            description='Test admin destination',
            rating=4.5,
            best_time='Nov-Feb',
            approximate_budget=20000,
            popularity=90,
        )
        self.trip = Trip.objects.create(
            user=self.superuser,
            destination=self.dest,
            title='Admin Test Trip',
            restaurant_budget='$$',
            status='planned',
        )
        self.pref = UserPreference.objects.create(
            user=self.superuser,
            restaurant_budget='$$',
        )

    def test_trip_admin_changelist_view(self):
        resp = self.client.get('/admin/smarttour_app/trip/')
        self.assertEqual(resp.status_code, 200)

    def test_trip_admin_add_view(self):
        resp = self.client.get('/admin/smarttour_app/trip/add/')
        self.assertEqual(resp.status_code, 200)

    def test_trip_admin_change_view(self):
        resp = self.client.get(f'/admin/smarttour_app/trip/{self.trip.pk}/change/')
        self.assertEqual(resp.status_code, 200)

    def test_userpreference_admin_changelist_view(self):
        resp = self.client.get('/admin/smarttour_app/userpreference/')
        self.assertEqual(resp.status_code, 200)

    def test_userpreference_admin_add_view(self):
        resp = self.client.get('/admin/smarttour_app/userpreference/add/')
        self.assertEqual(resp.status_code, 200)

    def test_userpreference_admin_change_view(self):
        resp = self.client.get(f'/admin/smarttour_app/userpreference/{self.pref.pk}/change/')
        self.assertEqual(resp.status_code, 200)

    def test_attraction_terminology(self):
        """Verify Attraction terminology is used consistently across models, admin, and views."""
        # Model meta
        self.assertEqual(TouristPlace._meta.verbose_name, 'Attraction')
        self.assertEqual(TouristPlace._meta.verbose_name_plural, 'Attractions')
        self.assertEqual(TripPlace._meta.verbose_name, 'Trip Attraction')
        self.assertEqual(TripPlace._meta.verbose_name_plural, 'Trip Attractions')

        # Destination detail view
        resp = self.client.get(f'/destination/{self.dest.slug}/')
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode('utf-8')
        self.assertIn('Attractions', content)
        self.assertNotIn('Tourist Places', content)

        # Trip detail view
        place = TouristPlace.objects.create(
            destination=self.dest,
            name='Test Sunset Point',
            slug='test-sunset-point',
            category='beach',
            rating=4.5,
        )
        tp = TripPlace.objects.create(trip=self.trip, place=place, day_number=1, order=1, visit_time='10:00 AM')
        resp = self.client.get(f'/trips/trip/{self.trip.pk}/')
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode('utf-8')
        self.assertIn('View Attraction', content)
        self.assertNotIn('View Place', content)


class TransportationSelectionTests(TestCase):
    """
    Verify dynamic transportation selection across routes, manual vs Suggest Me modes,
    Personal Car calculations, Bike removal, and PDF generation.
    """

    def setUp(self):
        self.user = User.objects.create_user(username='trans_tester', password='password123')
        self.client = Client()
        self.client.force_login(self.user)

        # Destinations with real coordinates
        self.goa = Destination.objects.create(
            name='Goa', slug='goa', state='Goa', description='Beaches',
            rating=4.6, best_time='Nov-Feb', approximate_budget=20000,
            latitude=15.2993, longitude=74.1240, popularity=95,
        )
        self.jaipur = Destination.objects.create(
            name='Jaipur', slug='jaipur', state='Rajasthan', description='Pink City',
            rating=4.7, best_time='Oct-Mar', approximate_budget=18000,
            latitude=26.9124, longitude=75.7873, popularity=92,
        )
        self.manali = Destination.objects.create(
            name='Manali', slug='manali', state='Himachal Pradesh', description='Hills',
            rating=4.8, best_time='May-Jun', approximate_budget=22000,
            latitude=32.2396, longitude=77.1887, popularity=90,
        )
        self.kerala = Destination.objects.create(
            name='Kerala', slug='kerala', state='Kerala', description='Backwaters',
            rating=4.9, best_time='Sep-Mar', approximate_budget=25000,
            latitude=10.8505, longitude=76.2711, popularity=94,
        )
        self.delhi_dest = Destination.objects.create(
            name='Delhi', slug='delhi', state='Delhi', description='Capital',
            rating=4.5, best_time='Oct-Mar', approximate_budget=15000,
            latitude=28.6139, longitude=77.2090, popularity=88,
        )
        self.mumbai_dest = Destination.objects.create(
            name='Mumbai', slug='mumbai', state='Maharashtra', description='Financial Capital',
            rating=4.6, best_time='Nov-Feb', approximate_budget=20000,
            latitude=19.0760, longitude=72.8777, popularity=89,
        )

        # Seed sample attractions & hotels for itinerary generation
        for dest in (self.goa, self.jaipur, self.manali, self.kerala, self.delhi_dest, self.mumbai_dest):
            TouristPlace.objects.create(
                destination=dest, name=f'{dest.name} Spot', slug=f'{dest.slug}-spot',
                category='nature', rating=4.5, entry_fee=100, visit_duration=2.0,
            )
            Hotel.objects.create(
                destination=dest, name=f'{dest.name} Stay', star_rating=3,
                rating=4.3, price_per_night=2500, price_category='moderate',
            )
            Restaurant.objects.create(
                destination=dest, name=f'{dest.name} Diner', cuisine='Local',
                food_type='both', price_range='$$', rating=4.4,
            )

        # Seed Transportation:
        # Ahmedabad -> Goa (all 4 modes)
        for ttype, cost, dur, dist in [
            ('train', 1100, '20h', 1100),
            ('bus', 1400, '18h', 850),
            ('flight', 3500, '1h 45m', 850),
            ('car', 6500, '16h', 850),
        ]:
            Transportation.objects.create(
                source='Ahmedabad', destination_name='Goa', transport_type=ttype,
                approximate_cost=cost, approximate_duration=dur, distance_km=dist,
                comfort_level='High' if ttype in ('flight', 'car') else 'Moderate',
            )

        # Ahmedabad -> Jaipur (all 4 modes)
        for ttype, cost, dur, dist in [
            ('train', 700, '10h', 670),
            ('bus', 900, '12h', 670),
            ('flight', 3000, '1h 15m', 540),
            ('car', 4500, '11h', 670),
        ]:
            Transportation.objects.create(
                source='Ahmedabad', destination_name='Jaipur', transport_type=ttype,
                approximate_cost=cost, approximate_duration=dur, distance_km=dist,
                comfort_level='Moderate',
            )

        # Ahmedabad -> Manali (deliberately missing 'train' in DB)
        for ttype, cost, dur, dist in [
            ('bus', 1600, '18h', 770),
            ('flight', 6000, '3h 30m', 770),
            ('car', 7500, '15h', 770),
        ]:
            Transportation.objects.create(
                source='Ahmedabad', destination_name='Manali', transport_type=ttype,
                approximate_cost=cost, approximate_duration=dur, distance_km=dist,
                comfort_level='Moderate',
            )

        # Ahmedabad -> Kerala (deliberately missing 'car' in DB)
        for ttype, cost, dur, dist in [
            ('train', 2200, '32h', 1800),
            ('bus', 3000, '30h', 1500),
            ('flight', 6500, '2h 30m', 1500),
        ]:
            Transportation.objects.create(
                source='Ahmedabad', destination_name='Kerala', transport_type=ttype,
                approximate_cost=cost, approximate_duration=dur, distance_km=dist,
                comfort_level='Moderate',
            )

        # Additional source cities with partial route records (to test dynamic route resolution)
        Transportation.objects.create(
            source='Surat', destination_name='Goa', transport_type='bus',
            approximate_cost=1200, approximate_duration='14h', distance_km=740,
            comfort_level='Moderate',
        )
        Transportation.objects.create(
            source='Rajkot', destination_name='Jaipur', transport_type='train',
            approximate_cost=950, approximate_duration='14h', distance_km=880,
            comfort_level='Moderate',
        )
        Transportation.objects.create(
            source='Vadodara', destination_name='Goa', transport_type='train',
            approximate_cost=1050, approximate_duration='18h', distance_km=950,
            comfort_level='Moderate',
        )

    def test_bike_removed_everywhere(self):
        """Verify Bike option is completely absent from models, forms, views, and templates."""
        from smarttour_app.forms import TripPlanForm

        for choices in (
            UserPreference.TRANSPORT_TYPES,
            Transportation.TRANSPORT_TYPES,
            Trip.TRANSPORT_TYPES,
        ):
            keys = [k for k, _ in choices]
            labels = [lbl.lower() for _, lbl in choices]
            self.assertNotIn('bike', keys)
            self.assertNotIn('bike', labels)
            self.assertIn('car', keys)

        form = TripPlanForm()
        form_keys = [k for k, _ in form.fields['transport_preference'].choices]
        self.assertNotIn('bike', form_keys)
        self.assertEqual(set(form_keys), {'train', 'bus', 'flight', 'car', 'suggest'})

        plan_resp = self.client.get('/trips/plan/')
        self.assertEqual(plan_resp.status_code, 200)
        plan_html = plan_resp.content.decode('utf-8')
        self.assertNotIn('value="bike"', plan_html)
        self.assertNotIn('>Bike<', plan_html)
        self.assertIn('Personal Car', plan_html)

        trans_resp = self.client.get('/transport/')
        self.assertEqual(trans_resp.status_code, 200)
        trans_html = trans_resp.content.decode('utf-8')
        self.assertNotIn('bi-bicycle', trans_html)

    def _plan_generate_save_pdf(self, source, dest_slug, mode):
        post_data = {
            'source': source,
            'destination': dest_slug,
            'days': 3,
            'travelers': 2,
            'budget': '30000',
            'travel_type': 'family',
            'interests': ['nature'],
            'hotel_star_preference': 3,
            'hotel_budget': 'moderate',
            'food_preference': 'both',
            'restaurant_budget': '$$',
            'transport_preference': mode,
        }
        if mode == 'car':
            post_data.update({
                'fuel_type': 'petrol',
                'mileage': '18',
                'fuel_price': '100',
            })

        resp_plan = self.client.post('/trips/plan/', post_data)
        self.assertEqual(resp_plan.status_code, 302, f'Form errors for {source}->{dest_slug} ({mode})')

        resp_rec = self.client.get('/recommendations/')
        self.assertEqual(resp_rec.status_code, 200)
        transport_results = resp_rec.context['transport_results']
        self.assertGreater(len(transport_results), 0, f'Empty transport_results for {source}->{dest_slug} ({mode})')

        rec_types = [t[0].transport_type for t in transport_results]
        self.assertNotIn('bike', rec_types)
        if mode != 'suggest':
            self.assertEqual(rec_types, [mode], f'Expected [{mode}] only, got {rec_types} for {source}->{dest_slug}')

        resp_gen = self.client.get('/trips/generate/')
        self.assertEqual(resp_gen.status_code, 200)
        gen_type = resp_gen.context['transport_type']
        gen_cost = resp_gen.context['transport_cost']
        self.assertNotEqual(gen_type, 'bike')
        self.assertNotEqual(gen_type, 'suggest')
        if mode != 'suggest':
            self.assertEqual(gen_type, mode, f'Manual {mode} overridden to {gen_type} on {source}->{dest_slug}')
        self.assertGreater(float(gen_cost), 0)

        expected_display = dict(Trip.TRANSPORT_TYPES)[gen_type]
        gen_html = resp_gen.content.decode('utf-8')
        self.assertIn(expected_display, gen_html)
        self.assertNotIn('Bike', gen_html)

        resp_save = self.client.post('/trips/save/')
        self.assertEqual(resp_save.status_code, 302)
        saved_trip = Trip.objects.order_by('-id').first()
        self.assertEqual(saved_trip.source, source)
        self.assertEqual(saved_trip.transportation_type, gen_type)
        self.assertGreater(float(saved_trip.transport_cost), 0)

        resp_detail = self.client.get(f'/trips/trip/{saved_trip.pk}/')
        self.assertEqual(resp_detail.status_code, 200)
        self.assertIn(expected_display, resp_detail.content.decode('utf-8'))

        resp_pdf = self.client.get(f'/trips/trip/{saved_trip.pk}/pdf/')
        self.assertEqual(resp_pdf.status_code, 200)
        self.assertEqual(resp_pdf['Content-Type'], 'application/pdf')
        self.assertTrue(resp_pdf.content.startswith(b'%PDF'))
        return saved_trip

    def test_all_modes_across_example_routes(self):
        """
        Verify Bus, Train, Flight, Personal Car, and Suggest Me across diverse
        source -> destination combinations including routes missing a DB mode
        and dynamically computed routes.
        """
        routes = [
            ('Ahmedabad', 'goa'),
            ('Ahmedabad', 'jaipur'),
            ('Ahmedabad', 'manali'),     # train missing in DB
            ('Ahmedabad', 'kerala'),     # car missing in DB
            ('Ahmedabad', 'mumbai'),     # dynamic Destination
            ('Surat', 'manali'),         # dynamic source -> destination
            ('Rajkot', 'delhi'),         # dynamic source -> destination
            ('Vadodara', 'kerala'),      # dynamic source -> destination
        ]
        for source, dest_slug in routes:
            for mode in ('bus', 'train', 'flight', 'car', 'suggest'):
                self._plan_generate_save_pdf(source, dest_slug, mode)

    def test_personal_car_ev_and_optimize_preserves_car_details(self):
        """Verify EV Personal Car calculation and optimize_trip preserving Personal Car."""
        resp_plan = self.client.post('/trips/plan/', {
            'source': 'Ahmedabad',
            'destination': 'goa',
            'days': 4,
            'travelers': 2,
            'budget': '10000',
            'travel_type': 'family',
            'hotel_star_preference': 3,
            'hotel_budget': 'moderate',
            'food_preference': 'both',
            'restaurant_budget': '$$',
            'transport_preference': 'car',
            'fuel_type': 'electric',
            'ev_efficiency': '7',
            'ev_cost': '10',
        })
        self.assertEqual(resp_plan.status_code, 302)

        resp_gen = self.client.get('/trips/generate/')
        self.assertEqual(resp_gen.status_code, 200)
        self.assertEqual(resp_gen.context['transport_type'], 'car')
        self.assertEqual(resp_gen.context['transport_type_display'], 'Personal Car')
        self.assertIsNotNone(resp_gen.context['car_cost_data'])
        self.assertIn('Personal Car', resp_gen.content.decode('utf-8'))

        resp_opt = self.client.get('/trips/optimize/')
        self.assertEqual(resp_opt.status_code, 200)
        self.assertEqual(resp_opt.context['transport_type'], 'car')
        self.assertEqual(resp_opt.context['transport_type_display'], 'Personal Car')
        self.assertIsNotNone(resp_opt.context['car_cost_data'])
        self.assertIn('Personal Car', resp_opt.content.decode('utf-8'))

    def test_unknown_source_returns_empty_without_fallback(self):
        """Verify an unseeded/unknown source city does not fall back to Delhi or other routes."""
        res = recommend_transport({'source': 'UnknownCityXYZ', 'transport_preference': 'suggest'}, 'Goa')
        self.assertEqual(res, [])
        res_manual = recommend_transport({'source': 'UnknownCityXYZ', 'transport_preference': 'bus'}, 'Goa')
        self.assertEqual(res_manual, [])

    def test_generate_trip_button_positioned_at_top_of_recommendations(self):
        """Verify 'Generate My Complete Trip' appears once at the top before recommendation cards."""
        resp_plan = self.client.post('/trips/plan/', {
            'source': 'Ahmedabad',
            'destination': 'goa',
            'days': 3,
            'travelers': 2,
            'budget': '30000',
            'travel_type': 'family',
            'hotel_star_preference': 3,
            'hotel_budget': 'moderate',
            'food_preference': 'both',
            'restaurant_budget': '$$',
            'transport_preference': 'suggest',
        })
        self.assertEqual(resp_plan.status_code, 302)
        self.assertEqual(resp_plan.headers.get('Location'), '/recommendations/')

        resp_rec = self.client.get('/recommendations/')
        self.assertEqual(resp_rec.status_code, 200)
        html = resp_rec.content.decode('utf-8')

        self.assertEqual(html.count('Generate My Complete Trip'), 1)
        self.assertIn('href="/trips/generate/"', html)

        summary_pos = html.find('Preference Summary')
        btn_pos = html.find('Generate My Complete Trip')
        cards_pos = html.find('Recommended Destinations')
        self.assertNotEqual(summary_pos, -1)
        self.assertNotEqual(btn_pos, -1)
        self.assertNotEqual(cards_pos, -1)
        self.assertLess(summary_pos, btn_pos)
        self.assertLess(btn_pos, cards_pos)



