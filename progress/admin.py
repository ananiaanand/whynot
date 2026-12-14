from django.contrib import admin

from .models import JourneyBaseline


@admin.register(JourneyBaseline)
class JourneyBaselineAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'completed_days',
        'total_days',
        'status',
        'start_date',
        'active_anchor_date',
    )
