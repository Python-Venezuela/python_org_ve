from django.urls import path

from pyve_web.pyve_subscribers.views import subscriber_new, verify_email

app_name = 'pyve_subscribers'

urlpatterns = [
    path('new/', subscriber_new, name='subscribe-new'),
    path('verify/<str:token>/', verify_email, name='verify-email'),
]
