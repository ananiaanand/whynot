from django import forms

from .models import NotificationPreference


class NotificationPreferenceForm(forms.ModelForm):
    class Meta:
        model = NotificationPreference
        fields = (
            'notifications_enabled',
            'morning_enabled',
            'morning_time',
            'evening_enabled',
            'evening_time',
            'checkin_enabled',
            'checkin_time',
            'companion_enabled',
            'companion_time',
            'quiet_hours_enabled',
            'quiet_start',
            'quiet_end',
            'browser_notifications_enabled',
        )
        labels = {
            'notifications_enabled': 'Enable daily reminders',
            'morning_enabled': '07:50 Morning message',
            'morning_time': 'MORNING TIME',
            'evening_enabled': '18:00 Evening encouragement',
            'evening_time': 'EVENING TIME',
            'checkin_enabled': '22:00 Missing-update check-in',
            'checkin_time': 'CHECK-IN TIME',
            'companion_enabled': '22:30 Companion follow-up (if incomplete)',
            'companion_time': 'COMPANION TIME',
            'quiet_hours_enabled': 'Enable quiet hours',
            'quiet_start': 'QUIET HOURS START',
            'quiet_end': 'QUIET HOURS END',
            'browser_notifications_enabled': 'Allow browser notifications when granted',
        }
        widgets = {
            'morning_time': forms.TimeInput(attrs={'type': 'time'}),
            'evening_time': forms.TimeInput(attrs={'type': 'time'}),
            'checkin_time': forms.TimeInput(attrs={'type': 'time'}),
            'companion_time': forms.TimeInput(attrs={'type': 'time'}),
            'quiet_start': forms.TimeInput(attrs={'type': 'time'}),
            'quiet_end': forms.TimeInput(attrs={'type': 'time'}),
        }


class DeleteAccountForm(forms.Form):
    confirm_phrase = forms.CharField(
        label='TYPE DELETE TO CONFIRM',
        widget=forms.TextInput(attrs={'placeholder': 'DELETE'}),
    )
    password = forms.CharField(
        label='CURRENT PASSWORD',
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_confirm_phrase(self):
        val = (self.cleaned_data.get('confirm_phrase') or '').strip()
        if val != 'DELETE':
            raise forms.ValidationError('Type DELETE in all caps to confirm.')
        return val

    def clean_password(self):
        password = self.cleaned_data.get('password') or ''
        if not self.user.check_password(password):
            raise forms.ValidationError('Incorrect password.')
        return password
