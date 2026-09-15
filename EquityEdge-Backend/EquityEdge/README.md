# EquityEdge Backend API

Institutional Django REST API backend supporting role-based Indian equity trading, store isolation, Indian GST billing, and deep learning trade analytics.

## Tech Stack
- Python 3.11+ & Django 6.0.2
- Django REST Framework 3.17.0
- MongoDB 6.0+ via django-mongodb-backend & pymongo
- SimpleJWT with custom MongoDB token rotation and blacklisting
- TensorFlow 2.18 / Keras 3 (StockFusion v2 Inference Engine)
- ReportLab 4.4+ (Indian GST & Expense PDF Streaming)
- drf-spectacular (OpenAPI 3.0, Swagger UI, ReDoc)

## Base API Endpoint
http://127.0.0.1:8000/api/

## Swagger Documentation
http://127.0.0.1:8000/api/docs/

## Quick Start
`powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py seed_data
python manage.py runserver 127.0.0.1:8000
`

Refer to the root [README.md](../../README.md) for master architecture and workflow diagrams.\n