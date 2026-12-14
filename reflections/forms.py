from django import forms

from .models import DailyReflection


class DailyReflectionForm(forms.ModelForm):
    class Meta:
        model = DailyReflection
        fields = ('body',)
        labels = {
            'body': "TODAY'S FIELD NOTE",
        }
        widgets = {
            'body': forms.Textarea(
                attrs={
                    'rows': 6,
                    'placeholder': 'What felt clear today? What took effort? Leave an honest mark.',
                }
            ),
        }

    def clean_body(self):
        body = (self.cleaned_data.get('body') or '').strip()
        if not body:
            raise forms.ValidationError(
                'Write a short field note before saving.'
            )
        return body
