from django.urls import path
from . import views

urlpatterns = [

    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('destinations/', views.destination_list, name='destination_list'),
    path('destination/<slug:slug>/', views.destination_detail, name='destination_detail'),
    path('place/<slug:slug>/', views.place_detail, name='place_detail'),
    path('attractions/', views.attraction_list, name='attraction_list'),
    path('accounts/register/', views.register_view, name='register'),
    path('accounts/login/', views.login_view, name='login'),
    path('accounts/logout/', views.logout_view, name='logout'),
    path('accounts/dashboard/', views.dashboard_view, name='dashboard'),
    path('accounts/profile/', views.profile_view, name='profile'),
    path('accounts/password-reset/', views.password_reset_request_view, name='password_reset'),
    path('accounts/verify-otp/', views.verify_otp_view, name='verify_otp'),
    path('accounts/resend-otp/', views.resend_otp_view, name='resend_otp'),
    path('accounts/reset-password/', views.reset_password_view, name='reset_password'),
    path('hotels/', views.hotel_list, name='hotel_list'),
    path('hotels/<int:pk>/', views.hotel_detail, name='hotel_detail'),
    path('restaurants/', views.restaurant_list, name='restaurant_list'),
    path('restaurants/<int:pk>/', views.restaurant_detail, name='restaurant_detail'),
    path('transport/', views.transport_list, name='transport_list'),
    path('recommendations/', views.recommendations_view, name='recommendations'),
    path('trips/plan/', views.plan_trip, name='plan_trip'),
    path('trips/generate/', views.generate_trip, name='generate_trip'),
    path('trips/save/', views.save_trip, name='save_trip'),
    path('trips/optimize/', views.optimize_trip, name='optimize_trip'),
    path('trips/my-trips/', views.my_trips, name='my_trips'),
    path('trips/trip/<int:pk>/', views.trip_detail, name='trip_detail'),
    path('trips/trip/<int:pk>/delete/', views.delete_trip, name='delete_trip'),
    path('trips/trip/<int:pk>/pdf/', views.download_trip_pdf, name='download_pdf'),
    path('reviews/', views.review_list, name='review_list'),
    path('reviews/trip/<int:trip_id>/', views.review_trip, name='review_trip'),
    path('api/faqs/', views.faq_list_api, name='faq_list_api'),
]

