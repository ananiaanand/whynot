from django.urls import path

from . import views

app_name = 'progress'

urlpatterns = [
    path('journey/', views.journey_view, name='journey'),
]
