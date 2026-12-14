from django import forms

from .models import CompanionPreference


class CompanionMessageForm(forms.Form):
    content = forms.CharField(
        label='YOUR REPLY',
        max_length=500,
        widget=forms.TextInput(
            attrs={
                'placeholder': 'Tell her what got in the way, or pick a small next step...',
                'autocomplete': 'off',
            }
        ),
    )

    def clean_content(self):
        text = (self.cleaned_data.get('content') or '').strip()
        if not text:
            raise forms.ValidationError('Write a short message before sending.')
        return text


class CompanionPreferenceForm(forms.ModelForm):
    class Meta:
        model = CompanionPreference
        fields = (
            'companion_enabled',
            'is_muted',
            'voice_enabled',
            'ai_personalization_enabled',
            'allow_external_ai',
            'share_journal_context',
        )
        labels = {
            'companion_enabled': 'Enable 22:30 companion check-in',
            'is_muted': 'Mute companion prompts',
            'voice_enabled': 'Enable optional voice controls (mic + read aloud)',
            'ai_personalization_enabled': 'Personalise replies with your skill names & 7-day consistency',
            'allow_external_ai': 'Allow server-side external AI model (when configured)',
            'share_journal_context': 'Allow sending today’s field note context (opt-in)',
        }
