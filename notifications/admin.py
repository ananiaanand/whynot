from django.contrib import admin

from .models import NotificationEvent, NotificationPreference


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'notifications_enabled',
        'morning_time',
        'evening_time',
        'checkin_time',
        'companion_time',
        'quiet_hours_enabled',
    )


@admin.register(NotificationEvent)
class NotificationEventAdmin(admin.ModelAdmin):
    list_display = ('user', 'local_date', 'kind', 'status', 'acknowledged_at')
    list_filter = ('kind', 'status', 'local_date')
