from django.urls import path

from . import views

app_name = 'reflections'

urlpatterns = [
    path('reflections/', views.reflections_home_view, name='home'),
    path(
        'reflections/autosave/',
        views.reflection_autosave_view,
        name='autosave',
    ),
    path(
        'reflections/<str:target_date>/',
        views.reflection_by_date_view,
        name='by_date',
    ),
]
