from django.urls import path

from . import views

app_name = 'accounts'

urlpatterns = [
    path('auth/signin/', views.signin_view, name='signin'),
    path('auth/signup/', views.signup_view, name='signup'),
    path('auth/signout/', views.signout_view, name='signout'),
    path(
        'onboarding/timezone/',
        views.timezone_onboarding_view,
        name='timezone_onboarding',
    ),
    path('profile/', views.profile_preferences_view, name='profile'),
]
