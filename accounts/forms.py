from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Profile, validate_iana_timezone

User = get_user_model()


class EmailSignInForm(forms.Form):
    email = forms.EmailField(
        label='EMAIL',
        widget=forms.EmailInput(
            attrs={'placeholder': 'you@example.com', 'autocomplete': 'email'}
        ),
    )
    password = forms.CharField(
        label='PASSWORD',
        strip=False,
        widget=forms.PasswordInput(
            attrs={'autocomplete': 'current-password'}
        ),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        email = (cleaned.get('email') or '').strip().lower()
        password = cleaned.get('password') or ''
        if email and password:
            self.user_cache = authenticate(
                self.request,
                username=email,
                password=password,
            )
            if self.user_cache is None:
                raise forms.ValidationError(
                    'Those credentials did not match a ledger account.'
                )
            if not self.user_cache.is_active:
                raise forms.ValidationError('This account is inactive.')
        return cleaned

    def get_user(self):
        return self.user_cache


class EmailSignUpForm(UserCreationForm):
    email = forms.EmailField(
        label='EMAIL',
        widget=forms.EmailInput(
            attrs={'placeholder': 'you@example.com', 'autocomplete': 'email'}
        ),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('email',)

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if User.objects.filter(username=email).exists() or User.objects.filter(
            email__iexact=email
        ).exists():
            raise forms.ValidationError(
                'An account with this email already exists.'
            )
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data['email']
        user.username = email
        user.email = email
        if commit:
            user.save()
        return user


class ProfileTimezoneForm(forms.ModelForm):
    REDUCED_MOTION_CHOICES = [
        ('', 'Follow device setting'),
        ('true', 'Reduced motion'),
        ('false', 'Standard subtle motion'),
    ]

    reduced_motion_choice = forms.ChoiceField(
        label='ANIMATIONS',
        choices=REDUCED_MOTION_CHOICES,
        required=False,
    )

    class Meta:
        model = Profile
        fields = (
            'display_name',
            'timezone',
            'completion_rule',
            'week_start_day',
        )
        labels = {
            'display_name': 'DISPLAY NAME (OPTIONAL)',
            'timezone': 'IANA TIMEZONE',
            'completion_rule': 'DAY COMPLETION RULE',
            'week_start_day': 'WEEK STARTS ON',
        }
        widgets = {
            'display_name': forms.TextInput(
                attrs={'placeholder': 'How the ledger greets you'}
            ),
            'timezone': forms.TextInput(
                attrs={'placeholder': 'e.g. Asia/Kolkata'}
            ),
            'completion_rule': forms.RadioSelect(),
            'week_start_day': forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            override = self.instance.reduced_motion_override
            self.fields['reduced_motion_choice'].initial = (
                '' if override is None else ('true' if override else 'false')
            )
            if not self.instance.timezone_confirmed and self.instance.timezone == 'UTC':
                self.fields['timezone'].initial = 'Asia/Kolkata'

    def clean_timezone(self):
        tz = (self.cleaned_data.get('timezone') or '').strip()
        validate_iana_timezone(tz)
        return tz

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.timezone_confirmed = True
        choice = self.cleaned_data.get('reduced_motion_choice', '')
        if choice == 'true':
            profile.reduced_motion_override = True
        elif choice == 'false':
            profile.reduced_motion_override = False
        else:
            profile.reduced_motion_override = None
        if commit:
            profile.save()
        return profile
