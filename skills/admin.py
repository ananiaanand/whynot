from django.contrib import admin

from .models import Skill


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'category', 'is_archived', 'created_at')
    list_filter = ('is_archived', 'accent_color')
    search_fields = ('name', 'category', 'user__email')
