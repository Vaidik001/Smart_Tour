from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator
from django.contrib.auth.hashers import make_password, check_password

from .image_utils import (
    IMAGE_HELP_TEXT,
    resolve_image_url,
    validate_tourism_image,
)


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=100, blank=True)
    email = models.EmailField(max_length=254, blank=True, default='')
    password = models.CharField(max_length=128, blank=True, default='', editable=False)
    phone = models.CharField(max_length=15, blank=True)
    bio = models.TextField(blank=True, max_length=300)

    class Meta:
        db_table = 'accounts_userprofile'

    def __str__(self):
        return f"{self.user.username}'s Profile"

    def save(self, *args, **kwargs):
        if self.user_id:
            try:
                if self.user:
                    if self.user.email and not self.email:
                        self.email = self.user.email
                    elif self.user.email and self.email != self.user.email:
                        self.email = self.user.email
                    if self.user.password and not self.password:
                        self.password = self.user.password
                    elif self.user.password and self.password != self.user.password:
                        self.password = self.user.password
            except Exception:
                pass
        if self.email is None:
            self.email = ''
        if self.password is None:
            self.password = ''
        super().save(*args, **kwargs)


RESTAURANT_BUDGET_MAP = {
    '$': 'Budget - ₹',
    '$$': 'Moderate - ₹₹',
    '$$$': 'Premium - ₹₹₹',
}


class UserPreference(models.Model):
    RESTAURANT_BUDGET_MAP = RESTAURANT_BUDGET_MAP

    TRAVEL_TYPES = [
        ('solo', 'Solo'),
        ('couple', 'Couple'),
        ('family', 'Family'),
        ('friends', 'Friends'),
    ]

    FOOD_TYPES = [
        ('veg', 'Vegetarian'),
        ('non_veg', 'Non-Vegetarian'),
        ('both', 'Both'),
    ]

    HOTEL_STARS = [
        (2, '2 Star'),
        (3, '3 Star'),
        (4, '4 Star'),
        (5, '5 Star'),
    ]

    HOTEL_BUDGET = [
        ('budget', 'Budget'),
        ('moderate', 'Moderate'),
        ('premium', 'Premium'),
    ]

    TRANSPORT_TYPES = [
        ('train', 'Train'),
        ('bus', 'Bus'),
        ('flight', 'Flight'),
        ('car', 'Personal Car'),
        ('suggest', 'Suggest For Me'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='preferences')
    travel_type = models.CharField(max_length=10, choices=TRAVEL_TYPES, default='family')
    budget = models.DecimalField(max_digits=10, decimal_places=2, default=20000)
    preferred_days = models.PositiveIntegerField(default=4)
    interests = models.CharField(max_length=500, blank=True, help_text='Comma-separated interests')
    food_preference = models.CharField(max_length=10, choices=FOOD_TYPES, default='both')
    cuisine_preference = models.CharField(max_length=200, blank=True, help_text='Comma-separated cuisines')
    hotel_star_preference = models.IntegerField(choices=HOTEL_STARS, default=3)
    hotel_budget = models.CharField(max_length=10, choices=HOTEL_BUDGET, default='moderate')
    transport_preference = models.CharField(max_length=10, choices=TRANSPORT_TYPES, default='suggest')
    restaurant_budget = models.CharField(max_length=5, default='$$')

    class Meta:
        db_table = 'accounts_userpreference'

    def __str__(self):
        return f"{self.user.username}'s Preferences"

    def get_interests_list(self):
        if not self.interests:
            return []
        return [i.strip() for i in self.interests.split(',') if i.strip()]

    def get_cuisines_list(self):
        if not self.cuisine_preference:
            return []
        return [c.strip() for c in self.cuisine_preference.split(',') if c.strip()]

    def get_restaurant_budget_display(self):
        return RESTAURANT_BUDGET_MAP.get(self.restaurant_budget, self.restaurant_budget or '—')


class Destination(models.Model):
    TRAVEL_TYPES = [
        ('solo', 'Solo'),
        ('couple', 'Couple'),
        ('family', 'Family'),
        ('friends', 'Friends'),
    ]
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    state = models.CharField(max_length=100)
    description = models.TextField()
    image = models.ImageField(
        upload_to='destinations/',
        blank=True,
        null=True,
        validators=[validate_tourism_image],
        help_text=IMAGE_HELP_TEXT,
    )
    rating = models.FloatField(default=4.0)
    best_time = models.CharField(max_length=100)
    approximate_budget = models.DecimalField(max_digits=10, decimal_places=2, default=15000)
    latitude = models.FloatField(default=0.0)
    longitude = models.FloatField(default=0.0)
    popularity = models.IntegerField(default=50, help_text='Popularity score 1-100')
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'destinations_destination'
        ordering = ['-popularity', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_image_url(self):
        if self.image:
            try:
                return self.image.url
            except (ValueError, OSError):
                pass
        return ''


class TouristPlace(models.Model):
    CATEGORIES = [
        ('nature', 'Nature'),
        ('historical', 'Historical'),
        ('adventure', 'Adventure'),
        ('beach', 'Beach'),
        ('religious', 'Religious'),
        ('wildlife', 'Wildlife'),
        ('shopping', 'Shopping'),
        ('food', 'Food'),
        ('photography', 'Photography'),
        ('culture', 'Culture'),
        ('monument', 'Monument'),
    ]

    destination = models.ForeignKey(Destination, on_delete=models.CASCADE, related_name='places')
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    image = models.ImageField(
        upload_to='places/',
        blank=True,
        null=True,
        validators=[validate_tourism_image],
        help_text=IMAGE_HELP_TEXT,
    )
    category = models.CharField(max_length=20, choices=CATEGORIES, default='nature')
    rating = models.FloatField(default=4.0)
    entry_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    opening_time = models.TimeField(default='09:00')
    closing_time = models.TimeField(default='18:00')
    visit_duration = models.FloatField(default=2.0, help_text='Recommended visit duration in hours')
    family_friendly = models.BooleanField(default=True)
    latitude = models.FloatField(default=0.0)
    longitude = models.FloatField(default=0.0)
    popularity = models.IntegerField(default=50)

    class Meta:
        db_table = 'destinations_touristplace'
        ordering = ['-rating', 'name']
        verbose_name = 'Attraction'
        verbose_name_plural = 'Attractions'

    def __str__(self):
        return f"{self.name} ({self.destination.name})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while TouristPlace.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_image_url(self):
        if self.image:
            try:
                return self.image.url
            except (ValueError, OSError):
                pass
        return ''

    def get_maps_url(self):
        if self.latitude and self.longitude:
            return f'https://www.google.com/maps/search/?api=1&query={self.latitude},{self.longitude}'
        return f'https://www.google.com/maps/search/?api=1&query={self.name}+{self.destination.name}'

    def get_category_icon(self):
        icons = {
            'nature': 'bi-tree',
            'historical': 'bi-bank2',
            'adventure': 'bi-flag',
            'beach': 'bi-water',
            'religious': 'bi-building',
            'wildlife': 'bi-globe-americas',
            'shopping': 'bi-bag',
            'food': 'bi-cup-straw',
            'photography': 'bi-camera',
            'culture': 'bi-palette',
            'monument': 'bi-statue',
        }
        return icons.get(self.category, 'bi-geo-alt')


class Hotel(models.Model):
    HOTEL_BUDGET = [
        ('budget', 'Budget'),
        ('moderate', 'Moderate'),
        ('premium', 'Premium'),
    ]

    destination = models.ForeignKey(Destination, on_delete=models.CASCADE, related_name='hotels')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to='hotels/',
        blank=True,
        null=True,
        validators=[validate_tourism_image],
        help_text=IMAGE_HELP_TEXT,
    )
    star_rating = models.IntegerField(choices=[(i, f'{i} Star') for i in range(2, 6)], default=3)
    rating = models.FloatField(default=4.0)
    price_per_night = models.DecimalField(max_digits=8, decimal_places=2, default=1500)
    price_category = models.CharField(max_length=10, choices=HOTEL_BUDGET, default='moderate')
    amenities = models.CharField(max_length=500, blank=True, help_text='Comma-separated amenities')
    family_friendly = models.BooleanField(default=True)
    latitude = models.FloatField(default=0.0)
    longitude = models.FloatField(default=0.0)
    booking_url = models.URLField(blank=True, help_text='External booking URL')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'hotels_hotel'
        ordering = ['-rating', 'star_rating']

    def __str__(self):
        return f"{self.name} ({self.destination.name})"

    def get_image_url(self):
        if self.image:
            try:
                return self.image.url
            except (ValueError, OSError):
                pass
        return ''

    def get_amenities_list(self):
        if not self.amenities:
            return []
        return [a.strip() for a in self.amenities.split(',') if a.strip()]

    def get_maps_url(self):
        if self.latitude and self.longitude:
            return f'https://www.google.com/maps/search/?api=1&query={self.latitude},{self.longitude}'
        return f'https://www.google.com/maps/search/?api=1&query={self.name}+{self.destination.name}'

    def get_stars_display(self):
        return '★' * self.star_rating + '☆' * (5 - self.star_rating)


class Restaurant(models.Model):
    FOOD_TYPES = [
        ('veg', 'Vegetarian'),
        ('non_veg', 'Non-Vegetarian'),
        ('both', 'Both'),
    ]

    PRICE_RANGES = [
        ('$', 'Budget - ₹'),
        ('$$', 'Moderate - ₹₹'),
        ('$$$', 'Premium - ₹₹₹'),
    ]

    destination = models.ForeignKey(Destination, on_delete=models.CASCADE, related_name='restaurants')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to='restaurants/',
        blank=True,
        null=True,
        validators=[validate_tourism_image],
        help_text=IMAGE_HELP_TEXT,
    )
    cuisine = models.CharField(max_length=200, help_text='Comma-separated cuisines')
    food_type = models.CharField(max_length=10, choices=FOOD_TYPES, default='both')
    price_range = models.CharField(max_length=5, choices=PRICE_RANGES, default='$$')
    rating = models.FloatField(default=4.0)
    opening_time = models.TimeField(default='09:00')
    closing_time = models.TimeField(default='22:00')
    family_friendly = models.BooleanField(default=True)
    latitude = models.FloatField(default=0.0)
    longitude = models.FloatField(default=0.0)
    map_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'restaurants_restaurant'
        ordering = ['-rating', 'name']

    def __str__(self):
        return f"{self.name} ({self.destination.name})"

    def get_image_url(self):
        if self.image:
            try:
                return self.image.url
            except (ValueError, OSError):
                pass
        return ''

    def get_cuisines_list(self):
        if not self.cuisine:
            return []
        return [c.strip() for c in self.cuisine.split(',') if c.strip()]

    def get_maps_url(self):
        if self.map_url:
            return self.map_url
        if self.latitude and self.longitude:
            return f'https://www.google.com/maps/search/?api=1&query={self.latitude},{self.longitude}'
        return f'https://www.google.com/maps/search/?api=1&query={self.name}+{self.destination.name}'

    def get_price_display_symbols(self):
        return self.get_price_range_display()

    def get_trip_count(self):
        """
        Dynamically calculate the number of distinct trips that have selected
        this restaurant via the TripRestaurant relationship without modifying the database.
        """
        if hasattr(self, '_trip_count'):
            return self._trip_count
        return self.triprestaurant_set.values('trip_id').distinct().count()

    @property
    def trip_count(self):
        """Property shortcut to get_trip_count()."""
        return self.get_trip_count()


class Transportation(models.Model):
    TRANSPORT_TYPES = [
        ('train', 'Train'),
        ('bus', 'Bus'),
        ('flight', 'Flight'),
        ('car', 'Personal Car'),
    ]

    source = models.CharField(max_length=100, default='Home')
    destination_name = models.CharField(max_length=100)
    transport_type = models.CharField(max_length=10, choices=TRANSPORT_TYPES)
    approximate_cost = models.DecimalField(max_digits=10, decimal_places=2, help_text='Per person approximate cost')
    approximate_duration = models.CharField(max_length=50, help_text='e.g., 5h 30m')
    distance_km = models.FloatField(default=0, help_text='One-way distance in km')
    comfort_level = models.CharField(max_length=20, default='Moderate', help_text='Low/Moderate/High')
    notes = models.TextField(blank=True)

    class Meta:
        db_table = 'transportation_transportation'
        ordering = ['approximate_cost']

    def __str__(self):
        return f"{self.source} -> {self.destination_name} ({self.get_transport_type_display()})"


class Trip(models.Model):
    STATUS_CHOICES = [
        ('planned', 'Planned'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    TRANSPORT_TYPES = [
        ('train', 'Train'),
        ('bus', 'Bus'),
        ('flight', 'Flight'),
        ('car', 'Personal Car'),
    ]

    TRAVEL_TYPES = [
        ('solo', 'Solo'),
        ('couple', 'Couple'),
        ('family', 'Family'),
        ('friends', 'Friends'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='trips')
    destination = models.ForeignKey(Destination, on_delete=models.SET_NULL, null=True, blank=True)
    source = models.CharField(max_length=100, blank=True, default='')
    title = models.CharField(max_length=200, default='My Trip')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    days = models.PositiveIntegerField(default=4)
    travelers = models.PositiveIntegerField(default=2)
    budget = models.DecimalField(max_digits=10, decimal_places=2, default=20000)
    estimated_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    travel_type = models.CharField(max_length=10, choices=TRAVEL_TYPES, default='family')
    interests = models.CharField(max_length=500, blank=True)
    food_preference = models.CharField(max_length=10, default='both')
    cuisine_preference = models.CharField(max_length=200, blank=True)
    hotel_star_preference = models.IntegerField(default=3)
    hotel_budget = models.CharField(max_length=10, default='moderate')
    restaurant_budget = models.CharField(max_length=5, default='$$')
    transport_preference = models.CharField(max_length=10, default='suggest')
    transportation_type = models.CharField(max_length=10, choices=TRANSPORT_TYPES, default='train')
    transport_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    selected_hotel = models.ForeignKey(Hotel, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='planned')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'trips_trip'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.user.username}"

    @property
    def is_over_budget(self):
        return float(self.estimated_cost) > float(self.budget)

    def get_restaurant_budget_display(self):
        return UserPreference.RESTAURANT_BUDGET_MAP.get(self.restaurant_budget, self.restaurant_budget or '—')


class TripPlace(models.Model):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='selected_places')
    place = models.ForeignKey(TouristPlace, on_delete=models.CASCADE)
    day_number = models.PositiveIntegerField(default=1)
    order = models.PositiveIntegerField(default=0)
    visit_time = models.CharField(max_length=20, blank=True)

    class Meta:
        db_table = 'trips_tripplace'
        ordering = ['day_number', 'order']
        verbose_name = 'Trip Attraction'
        verbose_name_plural = 'Trip Attractions'

    def __str__(self):
        return f"{self.trip.title} - Day {self.day_number} - {self.place.name}"


class TripRestaurant(models.Model):
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='selected_restaurants')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)

    class Meta:
        db_table = 'trips_triprestaurant'
        unique_together = ('trip', 'restaurant')

    def __str__(self):
        return f"{self.trip.title} - {self.restaurant.name}"


class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    trip = models.ForeignKey(Trip, on_delete=models.SET_NULL, null=True, blank=True)
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='1-5 stars'
    )
    comment = models.TextField(max_length=500, blank=True)
    recommendation_helpful = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='1-5: How useful was the recommendation?'
    )
    itinerary_rating = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text='1-5: How was the itinerary?'
    )
    would_use_again = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'reviews_review'
        ordering = ['-created_at']
        unique_together = [('user', 'trip')]

    def __str__(self):
        target = self.trip or "Trip"
        return f"{self.user.username} - {self.rating}★ - {target}"

    def get_star_display(self):
        return '★' * self.rating + '☆' * (5 - self.rating)


class PasswordResetOTP(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_otps')
    otp_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    attempts = models.IntegerField(default=0)

    class Meta:
        db_table = 'accounts_passwordresetotp'
        ordering = ['-created_at']

    def __str__(self):
        status = "Used" if self.is_used else ("Expired" if self.is_expired() else "Active")
        return f"OTP for {self.user.username} ({status})"

    def is_expired(self):
        return timezone.now() > self.expires_at

    def set_otp(self, raw_otp):
        self.otp_hash = make_password(str(raw_otp))

    def check_otp(self, raw_otp):
        return check_password(str(raw_otp), self.otp_hash)


class FAQ(models.Model):
    question = models.CharField(max_length=255, help_text="Predefined question for the chatbot")
    answer = models.TextField(help_text="Predefined answer displayed when question is selected")
    is_active = models.BooleanField(default=True, help_text="Designates whether this FAQ is visible on the frontend chatbot")
    display_order = models.PositiveIntegerField(default=0, help_text="Order in which question appears (lower numbers first)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'chatbot_faq'
        ordering = ['display_order', 'id']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'

    def __str__(self):
        return self.question


