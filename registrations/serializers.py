import re
from rest_framework import serializers
from .models import Registration

# Format international strict : + suivi de 8 à 15 chiffres (ex: +221771234567)
PHONE_REGEX = re.compile(r'^\+\d{8,15}$')


class RegistrationSerializer(serializers.ModelSerializer):
    # Honeypot anti-bot : champ caché côté frontend, jamais rempli par un humain
    website = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Registration
        fields = ["name", "email", "phone_whatsapp", "city", "website"]

    def validate_name(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Nom trop court.")
        return value

    def validate_city(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Ville requise.")
        return value

    def validate_phone_whatsapp(self, value):
        value = value.strip().replace(" ", "")
        if not PHONE_REGEX.match(value):
            raise serializers.ValidationError(
                "Le numéro doit être au format international, ex: +221771234567"
            )
        return value

    def validate_website(self, value):
        # Si ce champ caché est rempli, c'est un bot qui remplit tous les champs
        if value:
            raise serializers.ValidationError("Requête invalide.")
        return value