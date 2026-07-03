import hmac
import hashlib
from decimal import Decimal, InvalidOperation

from django.db import transaction, IntegrityError
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Order, PaymentEvent

SECRET = "XARALA_SECRET"


def verify_signature(data):
    """
    HMAC-SHA256 sur transaction_id + order_id + status + amount + timestamp.
    amount est normalisé en string via Decimal pour être stable
    peu importe si l'agrégateur envoie un int, un float ou une string.
    """
    try:
        amount_str = str(Decimal(str(data["amount"])))
    except (InvalidOperation, KeyError, TypeError):
        return False

    message = (
        f"{data.get('transaction_id')}"
        f"{data.get('order_id')}"
        f"{data.get('status')}"
        f"{amount_str}"
        f"{data.get('timestamp')}"
    )
    computed = hmac.new(
        SECRET.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(computed, str(data.get("signature", "")))


@api_view(["POST"])
def payment_webhook(request):
    data = request.data

    required_fields = ["transaction_id", "order_id", "status", "amount", "signature", "timestamp"]
    missing = [f for f in required_fields if f not in data]
    if missing:
        return Response({"error": f"Missing fields: {missing}"}, status=400)

    # 1. Vérifier signature
    if not verify_signature(data):
        return Response({"error": "Invalid signature"}, status=401)

    # 2. Vérifier commande
    try:
        order = Order.objects.get(id=data["order_id"])
    except Order.DoesNotExist:
        return Response({"error": "Order not found"}, status=404)
    except (ValueError, TypeError):
        return Response({"error": "Invalid order_id"}, status=400)

    try:
        received_amount = Decimal(str(data["amount"]))
    except (InvalidOperation, TypeError):
        return Response({"error": "Invalid amount"}, status=400)

    # 3. Traitement atomique : idempotence garantie par la contrainte unique en DB,
    # pas seulement par un check applicatif (protège contre les webhooks concurrents)
    try:
        with transaction.atomic():
            event = PaymentEvent.objects.create(
                transaction_id=data["transaction_id"],
                order=order,
                status=data["status"],
                amount=received_amount,
            )

            # 4. Vérifier cohérence du montant
            if order.amount != received_amount:
                event.processed = False
                event.save(update_fields=["processed"])
                # On ne rollback pas l'event : on veut tracer l'anomalie.
                return Response({"error": "Amount mismatch, anomaly logged"}, status=400)

            # 5. Vérifier le statut envoyé par l'agrégateur
            if data["status"] != "success":
                event.processed = True
                event.save(update_fields=["processed"])
                order.status = Order.FAILED
                order.save(update_fields=["status"])
                return Response({"message": "Payment marked as failed"}, status=200)

            # 6. Succès validé : marquer payé + livraison
            order.status = Order.PAID
            order.save(update_fields=["status"])

            event.processed = True
            event.save(update_fields=["processed"])

            # Simulation de livraison (log ; en vrai : appel HTTP sortant / tâche async)
            print(f"[DELIVERY] Course delivered for order {order.id}")

    except IntegrityError:
        # transaction_id déjà présent en DB -> webhook rejoué, on répond 200
        # pour que l'agrégateur arrête de réessayer.
        return Response({"message": "Already processed"}, status=200)

    return Response({"message": "Payment processed"}, status=200)