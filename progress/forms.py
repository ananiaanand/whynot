from django import forms


class BaselineStartDateForm(forms.Form):
    start_date = forms.DateField(
        label='JOURNEY START DATE (DAY 1 OF 1,509) — OPTIONAL',
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
        help_text=(
            'Leave blank to keep the 1,022-cell historical baseline undated. '
            'Set an explicit date only if you know when Day 1 began.'
        ),
    )
