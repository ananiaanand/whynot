from django.contrib import admin

from .models import CompanionConversation, CompanionMessage, CompanionPreference


@admin.register(CompanionPreference)
class CompanionPreferenceAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'companion_enabled',
        'is_muted',
        'share_journal_context',
        'voice_enabled',
    )


@admin.register(CompanionConversation)
class CompanionConversationAdmin(admin.ModelAdmin):
    list_display = ('user', 'local_date', 'character_state', 'updated_at')


@admin.register(CompanionMessage)
class CompanionMessageAdmin(admin.ModelAdmin):
    list_display = ('conversation', 'role', 'flagged_inappropriate', 'created_at')
    list_filter = ('role', 'flagged_inappropriate')
