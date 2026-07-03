from django.urls import path
from .views import payment_webhook

urlpatterns = [
    path("webhooks/payment", payment_webhook),
]