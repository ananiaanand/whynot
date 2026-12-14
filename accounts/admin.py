from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'display_name',
        'timezone',
        'timezone_confirmed',
        'completion_rule',
        'updated_at',
    )
    search_fields = ('user__email', 'display_name', 'timezone')
