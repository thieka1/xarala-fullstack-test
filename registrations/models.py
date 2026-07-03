from django.db import models

# Create your models here.
from django.db import models

class Registration(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone_whatsapp = models.CharField(max_length=20, unique=True)
    city = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    webhook_sent = models.BooleanField(default=False)
    webhook_attempts = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.name} <{self.email}>"