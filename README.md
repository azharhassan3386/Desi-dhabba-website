# Dasi Dhabba 🍛

A modern desi restaurant ordering website built with **Python Flask, SQLite, HTML, CSS and JavaScript**.

## Features
- Responsive Dasi Dhabba landing page
- Categorized food menu and search
- Shopping cart with quantity controls
- Customer checkout and order creation
- SQLite inventory and stock reduction
- Simple admin dashboard at `/admin`
- Production start command included for deployment

## Run locally
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5000/`.

## Deployment
Start command:
```bash
gunicorn app:app
```

> For production, move from SQLite to a persistent managed database such as PostgreSQL if the hosting platform uses ephemeral storage.
