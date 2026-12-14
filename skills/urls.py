from django.urls import path

from . import views

app_name = 'skills'

urlpatterns = [
    path('', views.today_view, name='today'),
    path('skills/', views.skill_list_view, name='list'),
    path('skills/new/', views.skill_create_view, name='create'),
    path('skills/<uuid:skill_id>/', views.skill_detail_view, name='detail'),
    path('skills/<uuid:skill_id>/edit/', views.skill_edit_view, name='edit'),
    path(
        'skills/<uuid:skill_id>/archive/',
        views.skill_archive_view,
        name='archive',
    ),
    path(
        'skills/<uuid:skill_id>/reactivate/',
        views.skill_reactivate_view,
        name='reactivate',
    ),
]
