from django import forms

from .models import Skill


class SkillForm(forms.ModelForm):
    class Meta:
        model = Skill
        fields = ('name', 'category', 'description', 'icon', 'accent_color')
        labels = {
            'name': 'SKILL NAME',
            'category': 'CATEGORY (OPTIONAL)',
            'description': 'DESCRIPTION (OPTIONAL)',
            'icon': 'PIXEL MARK',
            'accent_color': 'ACCENT TONE',
        }
        widgets = {
            'name': forms.TextInput(
                attrs={'placeholder': 'e.g. Piano sight-reading, Python systems'}
            ),
            'category': forms.TextInput(
                attrs={'placeholder': 'e.g. Music, Craft, Language'}
            ),
            'description': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'What deliberate practice looks like for this skill.',
                }
            ),
        }

    def clean_name(self):
        name = (self.cleaned_data.get('name') or '').strip()
        if not name:
            raise forms.ValidationError('Give this skill a clear name.')
        return name
