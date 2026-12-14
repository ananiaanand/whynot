from django.urls import path

from . import views

app_name = 'notifications'

urlpatterns = [
    path('notifications/', views.reminder_centre_view, name='centre'),
    path('notifications/poll/', views.poll_due_reminders_view, name='poll'),
    path(
        'notifications/<uuid:event_id>/acknowledge/',
        views.acknowledge_event_view,
        name='acknowledge',
    ),
    path(
        'notifications/<uuid:event_id>/dismiss/',
        views.dismiss_event_view,
        name='dismiss',
    ),
    path('settings/', views.settings_home_view, name='settings'),
    path('settings/export/json/', views.export_json_view, name='export_json'),
    path('settings/export/csv/', views.export_csv_zip_view, name='export_csv'),
    path(
        'settings/delete-account/',
        views.delete_account_view,
        name='delete_account',
    ),
]
