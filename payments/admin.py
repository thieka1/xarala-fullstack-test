from django.contrib import admin
from .models import Order, PaymentEvent

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "amount", "status", "paid_at")
    list_filter = ("status",)

@admin.register(PaymentEvent)
class PaymentEventAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "order", "status", "amount", "processed", "received_at")
    list_filter = ("status", "processed")