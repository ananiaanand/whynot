from django import forms

from .models import SkillEntry


class SkillEntryForm(forms.ModelForm):
    RATING_CHOICES = [
        (1, '1 of 5'),
        (2, '2 of 5'),
        (3, '3 of 5'),
        (4, '4 of 5'),
        (5, '5 of 5'),
    ]

    minutes = forms.IntegerField(
        label='MINUTES PRACTISED',
        min_value=1,
        max_value=1440,
        initial=15,
        widget=forms.NumberInput(
            attrs={
                'min': 1,
                'max': 1440,
                'step': 1,
                'inputmode': 'numeric',
                'aria-label': 'Minutes practised',
            }
        ),
    )
    rating = forms.TypedChoiceField(
        label='SELF-RATING',
        choices=RATING_CHOICES,
        coerce=int,
        initial=4,
        widget=forms.RadioSelect(),
    )

    class Meta:
        model = SkillEntry
        fields = ('minutes', 'rating', 'note')
        labels = {
            'note': 'PRACTICE NOTE (OPTIONAL)',
        }
        widgets = {
            'note': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'What clicked today, or what needs another pass tomorrow.',
                }
            ),
        }

    def clean_note(self):
        return (self.cleaned_data.get('note') or '').strip()
