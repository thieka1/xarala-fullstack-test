import hmac
import hashlib
from decimal import Decimal

SECRET = "XARALA_SECRET"

def build_payload(order_id, amount, status="success", tx="TX100", ts="2026-07-03T10:00:00Z"):
    amount_str = str(Decimal(str(amount)))
    message = f"{tx}{order_id}{status}{amount_str}{ts}"
    signature = hmac.new(SECRET.encode(), message.encode(), hashlib.sha256).hexdigest()
    return {
        "transaction_id": tx,
        "order_id": order_id,
        "status": status,
        "amount": amount,
        "timestamp": ts,
        "signature": signature,
    }

if __name__ == "__main__":
    import json
    print(json.dumps(build_payload(1, "15000.00"), indent=2))