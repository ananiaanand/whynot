from django.contrib import admin

from .models import DailyReflection


@admin.register(DailyReflection)
class DailyReflectionAdmin(admin.ModelAdmin):
    list_display = ('user', 'local_date', 'updated_at')
    list_filter = ('local_date',)
    search_fields = ('user__email', 'body')
