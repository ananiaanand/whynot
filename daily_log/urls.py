from django.urls import path

from . import views

app_name = 'daily_log'

urlpatterns = [
    path(
        'skills/<uuid:skill_id>/log/',
        views.log_today_skill_view,
        name='log_today',
    ),
    path(
        'skills/<uuid:skill_id>/log/edit/',
        views.edit_today_skill_view,
        name='edit_today',
    ),
]
