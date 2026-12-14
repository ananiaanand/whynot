from django.urls import path

from . import views

app_name = 'companion'

urlpatterns = [
    path('companion/', views.companion_home_view, name='home'),
    path('companion/chat/', views.companion_chat_api_view, name='chat_api'),
    path(
        'companion/voice/transcribe/',
        views.companion_transcribe_view,
        name='voice_transcribe',
    ),
    path('companion/controls/', views.companion_control_view, name='controls'),
    path(
        'companion/messages/<uuid:message_id>/report/',
        views.companion_report_view,
        name='report',
    ),
]
