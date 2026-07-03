from django.shortcuts import render

# Create your views here.
import time
import requests
from django.db import transaction, IntegrityError
from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .models import Registration
from .serializers import RegistrationSerializer

# URL mockée du système d'automatisation (HubSpot, Zapier, n8n, etc.)
# Remplace par une vraie URL de test sur https://webhook.site pour voir les requêtes arriver
WEBHOOK_URL = "https://webhook.site/replace-with-a-real-mock-url"


class RegistrationThrottle(AnonRateThrottle):
    """Limite les inscriptions par IP anonyme : 5/min (configurable dans settings.py)."""
    scope = "registration"


def send_webhook(registration, max_retries=3, base_delay=0.5):
    """
    Envoi synchrone avec retry exponentiel simple.
    En production : à déplacer dans une tâche async (Celery) pour ne pas
    bloquer la réponse HTTP sur un service tiers potentiellement lent.
    """
    payload = {
        "event": "registration.created",
        "name": registration.name,
        "email": registration.email,
        "phone_whatsapp": registration.phone_whatsapp,
        "city": registration.city,
        "created_at": registration.created_at.isoformat(),
    }

    delay = base_delay
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.post(WEBHOOK_URL, json=payload, timeout=3)
            if resp.status_code < 300:
                registration.webhook_sent = True
                registration.webhook_attempts = attempt
                registration.save(update_fields=["webhook_sent", "webhook_attempts"])
                return True
        except requests.RequestException:
            pass

        if attempt < max_retries:
            time.sleep(delay)
            delay *= 2  # backoff exponentiel : 0.5s, 1s, 2s...

    registration.webhook_attempts = max_retries
    registration.save(update_fields=["webhook_attempts"])
    return False


class RegistrationView(APIView):
    throttle_classes = [RegistrationThrottle]

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = dict(serializer.validated_data)
        data.pop("website", None)  # honeypot : jamais sauvegardé

        # 1. Check applicatif rapide (bonne UX, réponse claire sans exception)
        existing = Registration.objects.filter(
            Q(email=data["email"]) | Q(phone_whatsapp=data["phone_whatsapp"])
        ).first()
        if existing:
            return Response(
                {"message": "Vous êtes déjà inscrit(e) à cet événement.", "duplicate": True},
                status=200,
            )

        # 2. Filet de sécurité DB en cas de course (deux requêtes simultanées)
        try:
            with transaction.atomic():
                registration = Registration.objects.create(**data)
        except IntegrityError:
            return Response(
                {"message": "Vous êtes déjà inscrit(e) à cet événement.", "duplicate": True},
                status=200,
            )

        # 3. Webhook sortant avec retry (ne bloque pas la création si échec définitif)
        send_webhook(registration)

        return Response(
            {"message": "Inscription confirmée !", "duplicate": False},
            status=201,
        )