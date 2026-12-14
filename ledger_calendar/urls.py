from django.urls import path

from . import views

app_name = 'ledger_calendar'

urlpatterns = [
    path('calendar/', views.calendar_view, name='home'),
]
