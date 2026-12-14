from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('', include('skills.urls')),
    path('', include('daily_log.urls')),
    path('', include('reflections.urls')),
    path('', include('ledger_calendar.urls')),
    path('', include('progress.urls')),
    path('', include('notifications.urls')),
    path('', include('companion.urls')),
]
