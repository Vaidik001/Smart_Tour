from django import forms
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

import re
from .models import UserProfile, Destination, Review, Transportation


class RegisterForm(UserCreationForm):
    full_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your full name',
        })
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email',
        })
    )

    username = forms.CharField(
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Choose a username',
        })
    )

    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'At least 8 characters',
        })
    )

    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Re-enter your password',
        })
    )

    class Meta:
        model = User
        fields = ('full_name', 'username', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'An account with this email already exists.'
            )
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                'This username is already taken.'
            )
        return username

    def clean_password1(self):
        password = self.cleaned_data.get('password1')

        if len(password) < 8:
            raise forms.ValidationError(
                'Password must contain at least 8 characters.'
            )

        if not re.search(r'[A-Z]', password):
            raise forms.ValidationError(
                'Password must contain at least one uppercase letter.'
            )

        if not re.search(r'[a-z]', password):
            raise forms.ValidationError(
                'Password must contain at least one lowercase letter.'
            )

        if not re.search(r'[^A-Za-z0-9]', password):
            raise forms.ValidationError(
                'Password must contain at least one special character.'
            )

        return password

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('Passwords do not match.')

        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['full_name']

        if commit:
            user.save()
            UserProfile.objects.create(
                user=user,
                full_name=self.cleaned_data['full_name'],
                email=user.email or '',
                password=user.password or '',
            )

        return user



class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username or email',
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Your password',
        })
    )


class RequestOTPForm(forms.Form):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your registered email',
            'autocomplete': 'email',
        })
    )


class VerifyOTPForm(forms.Form):
    otp = forms.CharField(
        max_length=6,
        min_length=6,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control text-center fw-bold fs-4',
            'placeholder': '• • • • • •',
            'maxlength': '6',
            'autocomplete': 'one-time-code',
            'pattern': '[0-9]{6}',
            'inputmode': 'numeric',
            'style': 'letter-spacing: 0.5rem;',
        })
    )

    def clean_otp(self):
        otp = self.cleaned_data.get('otp', '').strip()
        if not otp.isdigit() or len(otp) != 6:
            raise forms.ValidationError('Please enter a valid 6-digit numeric OTP.')
        return otp


class SetNewPasswordForm(forms.Form):
    new_password1 = forms.CharField(
        label='New Password',
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'At least 8 characters',
            'autocomplete': 'new-password',
        })
    )
    new_password2 = forms.CharField(
        label='Confirm New Password',
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Re-enter your new password',
            'autocomplete': 'new-password',
        })
    )

    def clean_new_password1(self):
        p1 = self.cleaned_data.get('new_password1')
        if len(p1) < 8:
            raise forms.ValidationError('Password must be at least 8 characters long.')
        if p1.isdigit():
            raise forms.ValidationError('Password cannot be entirely numeric.')
        return p1

    def clean_new_password2(self):
        p1 = self.cleaned_data.get('new_password1')
        p2 = self.cleaned_data.get('new_password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Passwords do not match.')
        return p2


class ProfileEditForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ('full_name', 'phone', 'bio')
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full name'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone number'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Tell us about yourself'}),
        }



INTEREST_CHOICES = [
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
]

CUISINE_CHOICES = [
    ('gujarati', 'Gujarati'),
    ('punjabi', 'Punjabi'),
    ('south_indian', 'South Indian'),
    ('rajasthani', 'Rajasthani'),
    ('continental', 'Continental'),
    ('fast_food', 'Fast Food'),
    ('street_food', 'Street Food'),
    ('local_specialties', 'Local Specialties'),
]


class TripPlanForm(forms.Form):
    source = forms.ChoiceField(
        choices=[],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
        error_messages={'required': 'Please select a starting city.'},
    )
    destination = forms.ChoiceField(
        choices=[],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
    )
    days = forms.IntegerField(
        min_value=1,
        max_value=10,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '1-10 days', 'min': '1', 'max': '10', 'step': '1'}),
        required=True,
    )
    travel_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        required=False,
    )
    travelers = forms.IntegerField(
        min_value=1,
        max_value=50,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'value': '2'}),
        required=True,
    )
    budget = forms.DecimalField(
        min_value=1000,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Total budget in ₹'}),
        required=True,
    )
    travel_type = forms.ChoiceField(
        choices=[
            ('solo', 'Solo'),
            ('couple', 'Couple'),
            ('family', 'Family'),
            ('friends', 'Friends'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
    )
    interests = forms.MultipleChoiceField(
        choices=INTEREST_CHOICES,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'interest-checkbox'}),
        required=False,
    )
    hotel_star_preference = forms.ChoiceField(
        choices=[(2, '2 Star'), (3, '3 Star'), (4, '4 Star'), (5, '5 Star')],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
    )
    hotel_budget = forms.ChoiceField(
        choices=[('budget', 'Budget'), ('moderate', 'Moderate'), ('premium', 'Premium')],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
    )
    food_preference = forms.ChoiceField(
        choices=[('veg', 'Vegetarian'), ('non_veg', 'Non-Vegetarian'), ('both', 'Both')],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
    )
    cuisine_preference = forms.MultipleChoiceField(
        choices=CUISINE_CHOICES,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'cuisine-checkbox'}),
        required=False,
    )
    restaurant_budget = forms.ChoiceField(
        choices=[('$', 'Budget - ₹'), ('$$', 'Moderate - ₹₹'), ('$$$', 'Premium - ₹₹₹')],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
    )
    transport_preference = forms.ChoiceField(
        choices=[
            ('train', 'Train'),
            ('bus', 'Bus'),
            ('flight', 'Flight'),
            ('car', 'Personal Car'),
            ('suggest', 'Suggest For Me'),
        ],
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'transport-select'}),
        required=True,
    )

    # Personal car fields (dynamic, required only if car selected)
    fuel_type = forms.ChoiceField(
        choices=[('petrol', 'Petrol'), ('diesel', 'Diesel'), ('cng', 'CNG'), ('electric', 'Electric')],
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False,
    )
    mileage = forms.FloatField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'km/l'}),
        required=False,
    )
    fuel_price = forms.FloatField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '₹ per liter'}),
        required=False,
    )
    ev_efficiency = forms.FloatField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'km per kWh'}),
        required=False,
    )
    ev_cost = forms.FloatField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '₹ per kWh'}),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Dynamically load unique available sources from Transportation records
        raw_sources = (
            Transportation.objects.exclude(source__isnull=True)
            .exclude(source__exact='')
            .values_list('source', flat=True)
            .distinct()
            .order_by('source')
        )
        unique_sources = []
        seen = set()
        for s in raw_sources:
            cleaned = s.strip() if s else ''
            if cleaned and cleaned.lower() not in seen:
                seen.add(cleaned.lower())
                unique_sources.append(cleaned)
        unique_sources.sort()

        if unique_sources:
            self.fields['source'].choices = [('', 'Select a starting city')] + [
                (s, s) for s in unique_sources
            ]
            self.fields['source'].required = True
        else:
            self.fields['source'].choices = [('', 'No sources available')]
            self.fields['source'].widget.attrs['disabled'] = 'disabled'
            self.fields['source'].required = False

        destinations = Destination.objects.all().order_by('name')
        self.fields['destination'].choices = [('', 'Select a destination')] + [
            (d.slug, f"{d.name}, {d.state}") for d in destinations
        ]
        today_str = timezone.now().date().isoformat()
        self.fields['travel_date'].widget.attrs['min'] = today_str

    def clean_source(self):
        source = self.cleaned_data.get('source', '')
        if self.fields['source'].required and not source:
            raise ValidationError('Please select a starting city.')
        return source.strip() if source else ''

    def clean_travel_date(self):
        travel_date = self.cleaned_data.get('travel_date')
        if travel_date:
            if travel_date < timezone.now().date():
                raise ValidationError('Travel date cannot be in the past. Please select today or a future date.')
        return travel_date

    def clean_budget(self):
        budget = self.cleaned_data.get('budget')
        if budget and budget < 1000:
            raise ValidationError('Budget must be at least ₹1,000.')
        return budget

    def clean_days(self):
        days = self.cleaned_data.get('days')
        if days and (days < 1 or days > 10):
            raise ValidationError('Trip duration must be between 1 and 10 days.')
        return days

    def clean_travelers(self):
        travelers = self.cleaned_data.get('travelers')
        if travelers and travelers < 1:
            raise ValidationError('At least 1 traveler is required.')
        return travelers

    def clean(self):
        cleaned_data = super().clean()
        transport = cleaned_data.get('transport_preference')
        fuel_type = cleaned_data.get('fuel_type')

        if transport == 'car':
            if not fuel_type:
                self.add_error('fuel_type', 'Fuel type is required for personal car.')
            if fuel_type and fuel_type != 'electric':
                if not cleaned_data.get('mileage') or cleaned_data.get('mileage') <= 0:
                    self.add_error('mileage', 'Valid vehicle mileage is required.')
                if not cleaned_data.get('fuel_price') or cleaned_data.get('fuel_price') <= 0:
                    self.add_error('fuel_price', 'Valid fuel price is required.')
            if fuel_type == 'electric':
                if not cleaned_data.get('ev_efficiency') or cleaned_data.get('ev_efficiency') <= 0:
                    self.add_error('ev_efficiency', 'Valid vehicle efficiency is required.')
                if not cleaned_data.get('ev_cost') or cleaned_data.get('ev_cost') <= 0:
                    self.add_error('ev_cost', 'Valid electricity cost is required.')

        return cleaned_data



class ReviewForm(forms.Form):
    rating = forms.IntegerField(
        min_value=1,
        max_value=5,
        widget=forms.HiddenInput(attrs={'id': 'rating-input'}),
        required=True,
    )
    comment = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Share your experience (optional, max 500 characters)',
            'maxlength': '500',
        }),
        required=False,
        max_length=500,
    )
    recommendation_helpful = forms.IntegerField(
        min_value=1,
        max_value=5,
        widget=forms.HiddenInput(attrs={'id': 'rec-rating-input'}),
        required=False,
    )
    itinerary_rating = forms.IntegerField(
        min_value=1,
        max_value=5,
        widget=forms.HiddenInput(attrs={'id': 'itin-rating-input'}),
        required=False,
    )
    would_use_again = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )

    def clean_rating(self):
        rating = self.cleaned_data.get('rating')
        if not rating or rating < 1 or rating > 5:
            raise forms.ValidationError('Please select a rating between 1 and 5.')
        return rating

    def clean_comment(self):
        comment = self.cleaned_data.get('comment')
        if comment and len(comment) > 500:
            raise forms.ValidationError('Comment must be 500 characters or less.')
        return comment

    def clean_recommendation_helpful(self):
        rating = self.cleaned_data.get('recommendation_helpful')
        if rating is not None and (rating < 1 or rating > 5):
            raise forms.ValidationError('Please select a rating between 1 and 5.')
        return rating

    def clean_itinerary_rating(self):
        rating = self.cleaned_data.get('itinerary_rating')
        if rating is not None and (rating < 1 or rating > 5):
            raise forms.ValidationError('Please select a rating between 1 and 5.')
        return rating

