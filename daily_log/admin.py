from django.contrib import admin

from .models import SkillEntry


@admin.register(SkillEntry)
class SkillEntryAdmin(admin.ModelAdmin):
    list_display = ('skill', 'user', 'local_date', 'minutes', 'rating')
    list_filter = ('local_date', 'rating')
    search_fields = ('skill__name', 'user__email', 'note')
