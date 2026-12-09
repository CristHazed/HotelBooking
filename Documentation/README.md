# Lushiux Hotel

Lushiux Hotel (The Canopy of Modern Escape) is a Django hotel booking website set in the Cebu mountains. It was developed as a collaborative academic project for Object-Oriented Programming (OOP) and Web Systems Development.

The project brings together modular Python code, Django views and templates, responsive HTML/CSS, and interactive client-side features for browsing suites and booking stays.

## Project team

Luces, Oño, Ouano, Pepito, P., and Rosal

## Technology

- Python 3.12 or newer
- Django 6.1.3
- SQLite for local development
- Pillow for image handling
- HTML, CSS, and JavaScript

Python 3.12+ is recommended for the Django version pinned in `requirements.txt`.

## Features

- Browse Standard, Deluxe, and VIP rooms and view room details and images.
- Create an account, sign in, and manage a guest profile.
- Select stay dates, guest counts, and optional experience packages.
- Submit a reservation and view its confirmation, receipt, and booking history.
- Cancel eligible reservations, subject to the 72-hour-before-check-in rule.
- Use staff room-management pages and Django Admin.
- Explore resort information, terms, and curated dining, wellness, leisure, and adventure experiences.

## Setup

Run these commands in the directory containing `manage.py` (`HotelBooking`):

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py migrate
```

If PowerShell blocks virtual-environment activation, use `\.venv\Scripts\python.exe` in place of `python` in the remaining commands.

To create a staff/admin account, run:

```powershell
python manage.py createsuperuser
```

## Run locally

Start Django from the same directory:

```powershell
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in a browser. The Django Admin is at [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/); the custom staff dashboard is at `/my-admin/`.

Uploaded room images are stored in `media/` during local development. Django serves them through the development server while `DEBUG` is enabled.

## Main booking workflow

1. Browse the landing page and choose a room type and capacity.
2. Sign in or create an account when prompted.
3. Enter guest details, stay dates, and the number of guests; add any desired experience packages.
4. Review the reservation and continue through the demo payment page.
5. View the confirmation/receipt and manage the reservation from **My Bookings**.

The About page describes Lushiux Hotel as located at Highland Canopy Ridge in the Cebu Mountains, with check-in at 3:00 PM and check-out at 12:00 PM. Contact: +639123456789 or concierge@lushiuxhotel.com.

## Project structure

```text
HotelBooking/
├── manage.py
├── requirements.txt
├── HotelBooking/       # Django settings and URL configuration
├── App/                # Models, forms, views, migrations, templates, and static assets
├── media/              # User-uploaded room images
└── db.sqlite3          # Local development database (created/updated by Django)
```

## Known limitations

- The payment step is a demonstration flow; it does not charge a card or connect to a payment provider.
- The included settings are for local development: `DEBUG` is enabled, the secret key is in source, and `ALLOWED_HOSTS` is empty. Configure secure environment-based settings before deployment.
- SQLite is used for local development. Use a production database and review transaction/concurrency behavior before handling real bookings.
- The project has known incomplete paths: the staff reservation verification view refers to a missing template, and an older unregistered room-search view refers to a missing template and an invalid field lookup.
- Booking-date validation and room availability can become inconsistent in edge cases; review these rules before production use.
- The email configuration is currently declared under `MAILERS`; Django expects `EMAIL_BACKEND` for email delivery configuration.

## Academic purpose

This project applies OOP concepts such as modular structure, encapsulation, and separation of data and behavior. It also connects front-end work—responsive layouts and interactive UI elements—with Django-based form handling, templates, and booking data flows.
