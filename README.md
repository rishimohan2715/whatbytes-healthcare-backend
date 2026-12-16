# Healthcare Backend — Django + DRF + JWT + PostgreSQL

A backend system for a healthcare application: user registration/login,
patient records, doctor records, and patient-doctor mappings, all behind
JWT authentication.

## Stack

- Django 5.2 + Django REST Framework
- PostgreSQL (via `psycopg2-binary`)
- JWT auth via `djangorestframework-simplejwt`
- Config via environment variables (`python-decouple`)

## Setup

1. **Clone and create a virtualenv**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Start PostgreSQL.** Easiest with Docker:
   ```bash
   docker compose up -d
   ```
   Or point `DB_HOST`/`DB_PORT`/etc. in `.env` at any Postgres instance you already have running.

3. **Configure environment variables**
   ```bash
   cp .env.example .env
   # then edit .env: set a real SECRET_KEY and your DB credentials
   ```

4. **Run migrations and start the server**
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

5. **Run the test suite**
   ```bash
   python manage.py test healthcare
   ```
   (17 tests, covering auth, ownership scoping, validation, and mapping rules.)

> **Note:** `.env` also supports `USE_SQLITE_FOR_DEV=True`, which swaps
> in a local SQLite file instead of Postgres. This exists purely so the
> test suite / a quick smoke test can run on a machine with no Postgres
> server reachable yet — leave it `False` (the default) for a real
> Postgres-backed run, per the assignment spec.

## API Reference

All endpoints below except register/login require `Authorization: Bearer <access_token>`.

### Auth
| Method | Endpoint | Body | Notes |
|---|---|---|---|
| POST | `/api/auth/register/` | `name, email, password` | Returns the created user (no password) |
| POST | `/api/auth/login/` | `email, password` | Returns `{access, refresh}` JWT pair |

### Patients
| Method | Endpoint | Notes |
|---|---|---|
| POST | `/api/patients/` | `name, age, gender, address` — creates a patient owned by the caller |
| GET | `/api/patients/` | Lists only patients created by the authenticated user |
| GET | `/api/patients/<id>/` | 403 if you don't own this patient |
| PUT | `/api/patients/<id>/` | Owner-only |
| DELETE | `/api/patients/<id>/` | Owner-only |

### Doctors
| Method | Endpoint | Notes |
|---|---|---|
| POST | `/api/doctors/` | `name, specialization, email, phone_number` |
| GET | `/api/doctors/` | Any authenticated user sees all doctors |
| GET / PUT / DELETE | `/api/doctors/<id>/` | |

### Patient-Doctor Mappings
| Method | Endpoint | Notes |
|---|---|---|
| POST | `/api/mappings/` | `patient, doctor` (IDs) — you can only map patients you own |
| GET | `/api/mappings/` | All your mappings |
| GET | `/api/mappings/<patient_id>/` | All doctors assigned to that patient |
| DELETE | `/api/mappings/<id>/` | Removes a mapping (id is the mapping's own pk) |

A ready-to-import Postman collection is in `postman_collection.json` —
running Login first auto-populates the access token for every
subsequent request via a test script.

## Design decisions worth knowing cold for the interview

- **Why email-based login instead of Django's default username?** The
  spec's register/login fields are name/email/password with no
  username, so `email` is stored as the `username` field under the
  hood and `authenticate()` is called with `username=email`.
- **Why does `GET /api/patients/` filter by creator but
  `GET /api/doctors/` doesn't?** The spec explicitly says patients are
  "created by the authenticated user" for listing, but doctors are
  just "retrieve all doctors" — doctors are treated as a shared
  directory, patients as private records.
- **Why one view class (`MappingByPatientOrIdView`) for two mapping
  routes?** The spec reuses the same URL shape
  (`/api/mappings/<id>/`) for two different things — GET by patient_id
  vs. DELETE by mapping_id — so one view dispatches on HTTP method
  rather than forcing two different URL patterns that don't match the
  spec.
- **Why reject duplicate patient-doctor mappings?** `unique_together`
  on the model plus a serializer-level check (so it fails with a clean
  400 instead of a raw IntegrityError/500).
- **Why can't you assign a doctor to someone else's patient?** The
  mapping serializer's `validate_patient` checks `patient.created_by`
  against the request user — this is the same ownership rule as the
  patient endpoints, just enforced one level deeper.
- **Error format:** a custom DRF exception handler
  (`healthcare/exceptions.py`) wraps every error response in
  `{"error": {"detail": ..., "status_code": ...}}` so API consumers
  don't need different parsing logic for validation errors vs. auth
  errors vs. 404s.
