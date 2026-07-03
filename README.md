# Xarala Full-Stack Technical Test

## Candidate

- Name: Thieka Sow
- Position: Full-Stack Developer

## Technologies

- Python
- Django
- Django REST Framework
- SQLite

## Project Description

This project was developed as part of the Xarala Full-Stack technical assessment.

### Part A
Implementation of a secure payment webhook with:

- Signature verification (HMAC)
- Idempotency
- Amount validation
- Atomic transaction
- Order update after successful payment

### Part C

System design answers covering:

- Production incident diagnosis
- Next.js performance optimization
- Testing strategy
- Technical debt management

## Installation

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## API Endpoint

```
POST /webhooks/payment
```

## AI Usage

ChatGPT was used as an assistant to discuss architecture, review code, and improve documentation. All implementation choices were understood, reviewed, and validated before integration.

## Future Improvements

- Asynchronous processing with Celery
- Monitoring and centralized logging
- Retry queue for webhook delivery
- Redis for advanced rate limiting