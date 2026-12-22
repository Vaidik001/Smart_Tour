from datetime import datetime, time
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.db.models import Count, F, Window
from django.db.models.functions import RowNumber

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
from .admin_pdf import (
    export_reviews_pdf,
    export_user_profiles_pdf,
    export_trips_pdf,
)


def _render_pdf_options_page(model_admin, request, queryset, title, from_date='', to_date='', export_mode='all'):
    """Renders the intermediate options page for PDF export with date range selection."""
    opts = model_admin.model._meta
    app_label = opts.app_label
    cancel_url = reverse(f'admin:{app_label}_{opts.model_name}_changelist')
    context = {
        **model_admin.admin_site.each_context(request),
        'title': f'Export {title} to PDF',
        'report_title': title,
        'queryset': queryset,
        'opts': opts,
        'app_label': app_label,
        'cancel_url': cancel_url,
        'from_date': from_date,
        'to_date': to_date,
        'export_mode': export_mode,
        'select_across': request.POST.get('select_across', '0'),
    }
    return TemplateResponse(request, 'admin/smarttour_app/export_pdf_date_range.html', context)


def handle_admin_pdf_export(model_admin, request, queryset, date_field_name, export_func, title):
    """
    Handles the 2-step PDF export workflow:
    1. Initial action post: renders the intermediate export-options page (All Data vs Date Range).
    2. Form submission ('apply' in request.POST): validates date range inputs, filters queryset,
       and triggers PDF download with metadata.
    """
    if 'apply' in request.POST:
        export_mode = request.POST.get('export_mode', 'all')
        if export_mode == 'all':
            return export_func(queryset, request=request, date_range_label="All Data")
        elif export_mode == 'date_range':
            from_str = request.POST.get('from_date', '').strip()
            to_str = request.POST.get('to_date', '').strip()

            if not from_str or not to_str:
                model_admin.message_user(
                    request,
                    "Both From Date and To Date are required for Date Range export.",
                    level=messages.ERROR,
                )
                return _render_pdf_options_page(
                    model_admin, request, queryset, title,
                    from_date=from_str, to_date=to_str, export_mode='date_range'
                )

            try:
                from_date = datetime.strptime(from_str, '%Y-%m-%d').date()
                to_date = datetime.strptime(to_str, '%Y-%m-%d').date()
            except ValueError:
                model_admin.message_user(
                    request,
                    "Invalid date format. Please select valid dates.",
                    level=messages.ERROR,
                )
                return _render_pdf_options_page(
                    model_admin, request, queryset, title,
                    from_date=from_str, to_date=to_str, export_mode='date_range'
                )

            if from_date > to_date:
                model_admin.message_user(
                    request,
                    "From Date cannot be after To Date.",
                    level=messages.ERROR,
                )
                return _render_pdf_options_page(
                    model_admin, request, queryset, title,
                    from_date=from_str, to_date=to_str, export_mode='date_range'
                )

            start_dt = datetime.combine(from_date, time.min)
            end_dt = datetime.combine(to_date, time.max)
            if timezone.is_aware(timezone.now()):
                tz = timezone.get_current_timezone()
                start_dt = timezone.make_aware(start_dt, tz)
                end_dt = timezone.make_aware(end_dt, tz)

            filter_kwargs = {f"{date_field_name}__range": (start_dt, end_dt)}
            filtered_qs = queryset.filter(**filter_kwargs)

            if not filtered_qs.exists():
                model_admin.message_user(
                    request,
                    "No records found for the selected date range.",
                    level=messages.WARNING,
                )
                return _render_pdf_options_page(
                    model_admin, request, queryset, title,
                    from_date=from_str, to_date=to_str, export_mode='date_range'
                )

            date_range_label = f"{from_date.strftime('%d %b %Y')} to {to_date.strftime('%d %b %Y')}"
            return export_func(filtered_qs, request=request, date_range_label=date_range_label)

    return _render_pdf_options_page(model_admin, request, queryset, title)


class ImagePreviewAdminMixin:
    """Show a thumbnail in list/change views when an ImageField named `image` exists."""

    def image_preview(self, obj):
        if obj.pk and getattr(obj, 'image', None):
            return format_html(
                '<img src="{}" alt="" style="height:48px;width:72px;object-fit:cover;'
                'border-radius:6px;background:#e8f3ee;" />',
                obj.image.url,
            )
        return mark_safe('<span style="color:#888;">No image</span>')

    image_preview.short_description = 'Image'

    def image_preview_large(self, obj):
        if obj.pk and getattr(obj, 'image', None):
            return format_html(
                '<img src="{}" alt="" style="max-height:180px;max-width:360px;object-fit:cover;'
                'border-radius:12px;box-shadow:0 4px 16px rgba(15,61,46,0.12);" />',
                obj.image.url,
            )

        return mark_safe(
            '<p style="color:#6b7a72;margin:0;">'
            'No image yet. Choose a file below and click Save. '
            'The photo will show on the website immediately.'
            '</p>'
        )

    image_preview_large.short_description = 'Current image'



class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fields = ('full_name', 'email', 'phone', 'bio')
    readonly_fields = ('email',)


class UserPreferenceInline(admin.StackedInline):
    model = UserPreference
    can_delete = False
    verbose_name_plural = 'Preferences'


class CustomUserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline, UserPreferenceInline)
    list_display = (
        'username',
        'first_name',
        'last_name',
        'email',
        'is_active',
        'is_staff',
        'is_superuser',
        'date_joined',
        'last_login',
    )
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'date_joined')
    search_fields = ('username', 'first_name', 'last_name', 'email')
    ordering = ('-date_joined',)


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'full_name',
        'get_email',
        'phone',
        'bio',
    )
    search_fields = ('user__username', 'full_name', 'phone', 'email', 'user__email')
    list_filter = ('user__is_active',)
    list_select_related = ('user',)
    readonly_fields = ('email',)
    fields = ('user', 'full_name', 'email', 'phone', 'bio')
    actions = ['export_as_pdf']

    @admin.action(description="Export selected to PDF")
    def export_as_pdf(self, request, queryset):
        return export_user_profiles_pdf(queryset, request)

    @admin.display(description='Email', ordering='email')
    def get_email(self, obj):
        return obj.email or obj.user.email or mark_safe('<span style="color:#888;">—</span>')


class RestaurantBudgetFilter(admin.SimpleListFilter):
    title = 'Restaurant Budget'
    parameter_name = 'restaurant_budget'

    def lookups(self, request, model_admin):
        return [
            ('$', 'Budget - ₹'),
            ('$$', 'Moderate - ₹₹'),
            ('$$$', 'Premium - ₹₹₹'),
        ]

    def queryset(self, request, queryset):
        val = self.value()
        if val:
            return queryset.filter(restaurant_budget=val)
        return queryset


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'travel_type',
        'budget',
        'preferred_days',
        'interests',
        'food_preference',
        'cuisine_preference',
        'hotel_star_preference',
        'hotel_budget',
        'transport_preference',
        'get_restaurant_budget',
    )
    list_filter = (
        'travel_type',
        'food_preference',
        'hotel_star_preference',
        'hotel_budget',
        'transport_preference',
        RestaurantBudgetFilter,
    )
    search_fields = ('user__username', 'interests', 'cuisine_preference')
    list_select_related = ('user',)

    @admin.display(description='Restaurant Budget', ordering='restaurant_budget')
    def get_restaurant_budget(self, obj):
        return obj.get_restaurant_budget_display()

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'restaurant_budget':
            from django import forms
            return forms.ChoiceField(
                choices=[
                    ('$', 'Budget - ₹'),
                    ('$$', 'Moderate - ₹₹'),
                    ('$$$', 'Premium - ₹₹₹'),
                ],
                initial='$$',
                label='Restaurant Budget',
                required=kwargs.get('required', False),
            )
        return super().formfield_for_dbfield(db_field, request, **kwargs)




# ==============================================================================
# Destinations & Attractions Admin
# ==============================================================================

class TouristPlaceInline(admin.TabularInline):
    model = TouristPlace
    verbose_name = 'Attraction'
    verbose_name_plural = 'Attractions'
    extra = 0
    fields = ('name', 'category', 'rating', 'image', 'visit_duration', 'entry_fee')
    show_change_link = True


@admin.register(Destination)
class DestinationAdmin(ImagePreviewAdminMixin, admin.ModelAdmin):
    list_display = (
        'image_preview', 'name', 'state', 'rating', 'best_time',
        'approximate_budget', 'is_featured', 'popularity',
    )
    list_display_links = ('image_preview', 'name')
    list_filter = ('state', 'is_featured')
    search_fields = ('name', 'state', 'description')
    list_editable = ('is_featured', 'popularity')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [TouristPlaceInline]
    readonly_fields = ('image_preview_large',)
    fieldsets = (
        ('Photo (shown on the website)', {
            'fields': ('image_preview_large', 'image'),
            'description': 'Upload a destination photo. After you save, it appears on Home, Destinations, and detail pages automatically.',
        }),
        ('Destination details', {
            'fields': ('name', 'slug', 'state', 'description', 'rating', 'best_time', 'approximate_budget'),
        }),
        ('Map & visibility', {
            'fields': ('latitude', 'longitude', 'popularity', 'is_featured'),
        }),
    )


@admin.register(TouristPlace)
class TouristPlaceAdmin(ImagePreviewAdminMixin, admin.ModelAdmin):
    list_display = (
        'image_preview', 'name', 'destination', 'category', 'rating',
        'entry_fee', 'visit_duration', 'family_friendly',
    )
    list_display_links = ('image_preview', 'name')
    list_filter = ('category', 'destination', 'family_friendly')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('rating', 'entry_fee', 'visit_duration')
    readonly_fields = ('image_preview_large',)
    fieldsets = (
        ('Photo (shown on the website)', {
            'fields': ('image_preview_large', 'image'),
        }),
        ('Attraction details', {
            'fields': ('destination', 'name', 'slug', 'category', 'description', 'rating'),
        }),
        ('Visit info', {
            'fields': (
                'entry_fee', 'opening_time', 'closing_time', 'visit_duration',
                'family_friendly', 'latitude', 'longitude', 'popularity',
            ),
        }),
    )


# ==============================================================================
# Hotels Admin
# ==============================================================================

@admin.register(Hotel)
class HotelAdmin(ImagePreviewAdminMixin, admin.ModelAdmin):
    list_display = (
        'image_preview', 'name', 'destination', 'star_rating', 'rating',
        'price_per_night', 'price_category', 'family_friendly',
    )
    list_display_links = ('image_preview', 'name')
    list_filter = ('star_rating', 'price_category', 'family_friendly', 'destination')
    search_fields = ('name', 'destination__name', 'amenities')
    list_editable = ('star_rating', 'rating', 'price_per_night', 'price_category')
    raw_id_fields = ('destination',)
    readonly_fields = ('image_preview_large',)
    fieldsets = (
        ('Photo (shown on the website)', {
            'fields': ('image_preview_large', 'image'),
            'description': 'Upload a hotel photo. After you save, it appears on Hotels and recommendation pages automatically.',
        }),
        ('Hotel details', {
            'fields': (
                'destination', 'name', 'description', 'star_rating', 'rating',
                'price_per_night', 'price_category', 'amenities', 'family_friendly',
            ),
        }),
        ('Location & booking', {
            'fields': ('latitude', 'longitude', 'booking_url'),
        }),
    )


# ==============================================================================
# Restaurants Admin
# ==============================================================================

class RestaurantTripUsageFilter(admin.SimpleListFilter):
    title = 'Trip Usage'
    parameter_name = 'trip_usage'

    def lookups(self, request, model_admin):
        return (
            ('used', 'Selected in trips (≥ 1)'),
            ('unused', 'Not in any trips (0)'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'used':
            return queryset.filter(triprestaurant__isnull=False).distinct()
        if self.value() == 'unused':
            return queryset.filter(triprestaurant__isnull=True)
        return queryset


@admin.register(Restaurant)
class RestaurantAdmin(ImagePreviewAdminMixin, admin.ModelAdmin):
    list_display = (
        'image_preview', 'name', 'destination', 'cuisine', 'food_type',
        'price_range', 'rating', 'trip_usage_count', 'family_friendly',
    )
    list_display_links = ('image_preview', 'name')
    list_filter = ('food_type', 'price_range', 'family_friendly', 'destination', RestaurantTripUsageFilter)
    search_fields = ('name', 'destination__name', 'cuisine')
    list_editable = ('food_type', 'price_range', 'rating')
    raw_id_fields = ('destination',)
    readonly_fields = ('image_preview_large', 'trip_usage_detail')
    fieldsets = (
        ('Photo (shown on the website)', {
            'fields': ('image_preview_large', 'image'),
            'description': 'Upload a restaurant or food photo. After you save, it appears on Restaurants pages automatically.',
        }),
        ('Restaurant details', {
            'fields': (
                'destination', 'name', 'description', 'cuisine', 'food_type',
                'price_range', 'rating', 'trip_usage_detail', 'opening_time', 'closing_time', 'family_friendly',
            ),
        }),
        ('Location', {
            'fields': ('latitude', 'longitude', 'map_url'),
        }),
    )

    def get_queryset(self, request):
        """Annotate each restaurant with its distinct trip usage count via TripRestaurant."""
        qs = super().get_queryset(request)
        return qs.annotate(
            _trip_count=Count('triprestaurant__trip', distinct=True)
        )

    @admin.display(description='Trips Selected', ordering='_trip_count')
    def trip_usage_count(self, obj):
        count = getattr(obj, '_trip_count', None)
        if count is None:
            count = obj.get_trip_count()
        if count == 0:
            return mark_safe('<span style="color:#94a3b8;font-size:12px;">0 trips</span>')
        return format_html(
            '<span style="font-weight:600;color:#0f3d2e;background:#e8f3ee;padding:3px 8px;border-radius:12px;font-size:12px;">'
            '{} trip{}</span>',
            count,
            '' if count == 1 else 's'
        )

    @admin.display(description='Trip Usage')
    def trip_usage_detail(self, obj):
        if not obj or not obj.pk:
            return "Available after saving."
        count = obj.get_trip_count()
        if count == 0:
            return mark_safe('<p style="color:#64748b;margin:0;">Not currently selected in any saved trips.</p>')

        trips = Trip.objects.filter(selected_restaurants__restaurant=obj).select_related('user').distinct()[:10]
        trip_items = "".join(
            format_html('<li><strong>{}</strong> (User: {})</li>', t.title, t.user.username)
            for t in trips
        )
        return format_html(
            '<div style="background:#f8fafc;padding:10px 14px;border-radius:8px;border:1px solid #e2e8f0;max-width:550px;">'
            '<div style="font-weight:600;color:#0f3d2e;margin-bottom:6px;">Selected in {} trip{}:</div>'
            '<ul style="margin:0;padding-left:18px;color:#334155;">{}</ul>'
            '</div>',
            count,
            '' if count == 1 else 's',
            mark_safe(trip_items)
        )


# ==============================================================================
# Transportation Admin
# ==============================================================================

@admin.register(Transportation)
class TransportationAdmin(admin.ModelAdmin):
    list_display = (
        'source', 'destination_name', 'transport_type',
        'approximate_cost', 'approximate_duration', 'distance_km', 'comfort_level',
    )
    list_filter = ('transport_type', 'comfort_level')
    search_fields = ('source', 'destination_name')
    list_editable = ('transport_type', 'approximate_cost', 'approximate_duration', 'comfort_level')


# ==============================================================================
# Trips Admin
# ==============================================================================

class TripPlaceInline(admin.TabularInline):
    model = TripPlace
    extra = 1


class TripRestaurantInline(admin.TabularInline):
    model = TripRestaurant
    extra = 1


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'user', 'source', 'destination', 'days', 'travelers',
        'budget', 'estimated_cost', 'status', 'created_at',
    )
    list_filter = ('status', 'travel_type', 'created_at')
    search_fields = ('title', 'user__username', 'source', 'destination__name')
    list_editable = ('status',)
    readonly_fields = ('created_at', 'updated_at')
    inlines = [TripPlaceInline, TripRestaurantInline]
    date_hierarchy = 'created_at'
    actions = ['export_as_pdf']

    @admin.action(description="Export selected to PDF")
    def export_as_pdf(self, request, queryset):
        return handle_admin_pdf_export(
            self, request, queryset,
            date_field_name='created_at',
            export_func=export_trips_pdf,
            title='Trips'
        )

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'restaurant_budget':
            from django import forms
            return forms.ChoiceField(
                choices=[
                    ('$', 'Budget - ₹'),
                    ('$$', 'Moderate - ₹₹'),
                    ('$$$', 'Premium - ₹₹₹'),
                ],
                initial='$$',
                label='Restaurant Budget',
                required=kwargs.get('required', False),
            )
        return super().formfield_for_dbfield(db_field, request, **kwargs)



def to_ordinal(n):
    """
    Safely convert integer to ordinal string:
    1 -> '1st', 2 -> '2nd', 3 -> '3rd', 4 -> '4th', etc.
    """
    if n is None:
        return "—"
    try:
        n = int(n)
    except (ValueError, TypeError):
        return str(n)
    if n <= 0:
        return "1st"
    if 11 <= (n % 100) <= 13:
        suffix = 'th'
    else:
        suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return f"{n}{suffix}"


@admin.register(TripPlace)
class TripPlaceAdmin(admin.ModelAdmin):
    list_display = (
        'trip_name',
        'place_name',
        'day_display',
        'order_display',
        'visit_time_display',
    )
    list_display_links = ('trip_name', 'place_name')
    list_select_related = ('trip', 'place')
    ordering = ('trip__title', 'trip_id', 'day_number', 'order', 'id')
    list_filter = ('trip', 'day_number', 'place__destination')
    search_fields = ('trip__title', 'place__name', 'trip__user__username')
    fields = ('trip', 'place', 'day_number', 'order', 'visit_time')
    list_per_page = 50

    def get_queryset(self, request):
        qs = super().get_queryset(request).select_related('trip', 'place')
        return qs.annotate(
            day_order=Window(
                expression=RowNumber(),
                partition_by=[F('trip_id'), F('day_number')],
                order_by=[F('order').asc(), F('id').asc()]
            )
        )

    @admin.display(description='Trip', ordering='trip__title')
    def trip_name(self, obj):
        return obj.trip.title

    @admin.display(description='Attraction', ordering='place__name')
    def place_name(self, obj):
        return obj.place.name

    @admin.display(description='Day', ordering='day_number')
    def day_display(self, obj):
        return f"Day {obj.day_number}"

    @admin.display(description='Order', ordering='order')
    def order_display(self, obj):
        val = getattr(obj, 'day_order', None)
        if val is None:
            val = obj.order + 1 if obj.order == 0 else obj.order
        return to_ordinal(val)

    @admin.display(description='Visit Time', ordering='visit_time')
    def visit_time_display(self, obj):
        return obj.visit_time if obj.visit_time else mark_safe('<span style="color:#94a3b8;">—</span>')


@admin.register(TripRestaurant)
class TripRestaurantAdmin(admin.ModelAdmin):
    list_display = ('trip', 'restaurant')
    search_fields = ('trip__title', 'restaurant__name')


# ==============================================================================
# Reviews Admin
# ==============================================================================

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        'user', 'trip', 'rating', 'recommendation_helpful',
        'itinerary_rating', 'comment', 'would_use_again', 'created_at',
    )
    list_filter = ('rating', 'recommendation_helpful', 'itinerary_rating', 'would_use_again', 'created_at')
    search_fields = ('user__username', 'comment', 'trip__title')
    list_editable = ('rating',)
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    actions = ['export_as_pdf']

    @admin.action(description="Export selected to PDF")
    def export_as_pdf(self, request, queryset):
        return handle_admin_pdf_export(
            self, request, queryset,
            date_field_name='created_at',
            export_func=export_reviews_pdf,
            title='Reviews'
        )


@admin.register(PasswordResetOTP)
class PasswordResetOTPAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at', 'expires_at', 'is_used', 'attempts')
    list_filter = ('is_used', 'created_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'expires_at', 'otp_hash')


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('question', 'display_order', 'is_active', 'updated_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('question', 'answer')
    list_editable = ('display_order', 'is_active')
    ordering = ('display_order', 'id')


