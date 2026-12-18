# Healthcare Backend

A REST API for managing patients, doctors, and patient-doctor assignments, built with Django and Django REST Framework. All resources are protected by JWT authentication, and patient records are scoped to the user who created them.

## Tech Stack

- **Framework:** Django 5.2, Django REST Framework
- **Database:** PostgreSQL (via `psycopg2-binary`)
- **Authentication:** JWT via `djangorestframework-simplejwt`
- **Configuration:** Environment variables via `python-decouple`

## Getting Started

### Prerequisites

- Python 3
- PostgreSQL 16 (or Docker, to run the bundled `docker-compose.yml`)

### Installation

1. Create and activate a virtual environment, then install dependencies:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Start PostgreSQL. With Docker:

   ```bash
   docker compose up -d
   ```

   Or point the `DB_*` variables at an existing PostgreSQL instance.

3. Create your environment file and set `SECRET_KEY` and the database credentials:

   ```bash
   cp .env.example .env
   ```

4. Apply migrations and start the development server:

   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

5. Run the test suite:

   ```bash
   python manage.py test healthcare
   ```

> **Development fallback:** Setting `USE_SQLITE_FOR_DEV=True` in `.env` switches the database to a local SQLite file. This is intended only for local testing without a running PostgreSQL server. Leave it unset or `False` for PostgreSQL.

## API Reference

All endpoints except register and login require the header `Authorization: Bearer <access_token>`.

### Authentication

| Method | Endpoint | Request Body | Description |
|---|---|---|---|
| POST | `/api/auth/register/` | `name`, `email`, `password` | Creates a user. Returns `id`, `name`, `email`. |
| POST | `/api/auth/login/` | `email`, `password` | Returns an `access` and `refresh` token pair. |

### Patients

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/patients/` | Creates a patient owned by the authenticated user. Body: `name`, `age`, `gender`, `address`. |
| GET | `/api/patients/` | Lists patients owned by the authenticated user. |
| GET | `/api/patients/<id>/` | Retrieves a patient. Returns 403 if the user does not own it. |
| PUT | `/api/patients/<id>/` | Updates a patient. Owner only. |
| DELETE | `/api/patients/<id>/` | Deletes a patient. Owner only. |

### Doctors

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/doctors/` | Creates a doctor. Body: `name`, `specialization`, `email`, `phone_number`. |
| GET | `/api/doctors/` | Lists all doctors. Visible to any authenticated user. |
| GET | `/api/doctors/<id>/` | Retrieves a doctor. |
| PUT | `/api/doctors/<id>/` | Updates a doctor. |
| DELETE | `/api/doctors/<id>/` | Deletes a doctor. |

### Patient-Doctor Mappings

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/mappings/` | Assigns a doctor to a patient. Body: `patient`, `doctor` (IDs). The user must own the patient. |
| GET | `/api/mappings/` | Lists mappings for patients owned by the authenticated user. |
| GET | `/api/mappings/<patient_id>/` | Lists all doctors assigned to the given patient. |
| DELETE | `/api/mappings/<id>/` | Removes a mapping by its own ID. |

Note that `GET` and `DELETE` on `/api/mappings/<id>/` interpret the ID differently: `GET` treats it as a patient ID, and `DELETE` treats it as a mapping ID.

## Postman

Import `postman_collection.json` into Postman. The Login request includes a test script that stores the returned access token as a collection variable, so subsequent requests authenticate automatically.

## Design Notes

- **Email-based login.** Registration and login use `email` rather than a username. Email is stored in Django's `username` field, and authentication is performed with `authenticate(username=email, ...)`.
- **Ownership rules.** Patients are private to their creator: only the owner can read, update, delete, or map them. Doctors are a shared directory visible to all authenticated users.
- **Shared mapping route.** `/api/mappings/<id>/` serves two operations, so one view class dispatches on HTTP method rather than defining two conflicting URL patterns.
- **Duplicate prevention.** A patient-doctor pair can be mapped only once. This is enforced by a `unique_together` constraint on the model and checked in the serializer, so duplicates return a 400 response instead of a database error.
- **Cross-user protection.** Mapping validation applies the same ownership check as the patient endpoints, so a user cannot assign a doctor to another user's patient.
- **Consistent error format.** A custom exception handler (`healthcare/exceptions.py`) wraps all errors as `{"error": {"detail": ..., "status_code": ...}}`.

## Testing

The test suite contains 17 tests across authentication, patient ownership, doctor access, and mapping rules. Run it with `python manage.py test healthcare`.
