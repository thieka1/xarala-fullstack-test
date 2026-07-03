from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Registration

@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone_whatsapp", "city", "webhook_sent", "created_at")
    list_filter = ("city", "webhook_sent")
    search_fields = ("name", "email", "phone_whatsapp")