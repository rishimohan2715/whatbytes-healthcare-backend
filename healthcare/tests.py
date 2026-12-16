from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Doctor, Patient, PatientDoctorMapping

User = get_user_model()


class AuthTests(APITestCase):
    def test_register_creates_user(self):
        resp = self.client.post(
            "/api/auth/register/",
            {"name": "Rishi", "email": "rishi@example.com", "password": "StrongPass123!"},
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email="rishi@example.com").exists())

    def test_register_rejects_duplicate_email(self):
        self.client.post(
            "/api/auth/register/",
            {"name": "Rishi", "email": "rishi@example.com", "password": "StrongPass123!"},
        )
        resp = self.client.post(
            "/api/auth/register/",
            {"name": "Rishi Again", "email": "rishi@example.com", "password": "StrongPass123!"},
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_returns_jwt_pair(self):
        self.client.post(
            "/api/auth/register/",
            {"name": "Rishi", "email": "rishi@example.com", "password": "StrongPass123!"},
        )
        resp = self.client.post(
            "/api/auth/login/", {"email": "rishi@example.com", "password": "StrongPass123!"}
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", resp.data)
        self.assertIn("refresh", resp.data)

    def test_login_rejects_wrong_password(self):
        self.client.post(
            "/api/auth/register/",
            {"name": "Rishi", "email": "rishi@example.com", "password": "StrongPass123!"},
        )
        resp = self.client.post(
            "/api/auth/login/", {"email": "rishi@example.com", "password": "WrongPassword!"}
        )
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedAPITestCase(APITestCase):
    """Base class that registers + logs in a user and authenticates the
    test client with the resulting access token."""

    def setUp(self):
        self.client.post(
            "/api/auth/register/",
            {"name": "Rishi", "email": "rishi@example.com", "password": "StrongPass123!"},
        )
        login = self.client.post(
            "/api/auth/login/", {"email": "rishi@example.com", "password": "StrongPass123!"}
        )
        self.access_token = login.data["access"]
        self.user = User.objects.get(email="rishi@example.com")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access_token}")


class PatientTests(AuthenticatedAPITestCase):
    def test_unauthenticated_request_is_rejected(self):
        self.client.credentials()
        resp = self.client.get("/api/patients/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_and_list_patient(self):
        resp = self.client.post(
            "/api/patients/", {"name": "John Doe", "age": 45, "gender": "M", "address": "Blr"}
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

        resp = self.client.get("/api/patients/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["name"], "John Doe")

    def test_create_patient_requires_age(self):
        resp = self.client.post("/api/patients/", {"name": "John Doe", "gender": "M"})
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", resp.data)

    def test_patients_are_scoped_to_their_creator(self):
        other = User.objects.create_user(username="other@example.com", email="other@example.com", password="x")
        Patient.objects.create(created_by=other, name="Not Mine", age=30, gender="F")

        resp = self.client.get("/api/patients/")
        self.assertEqual(len(resp.data), 0)

    def test_cannot_access_another_users_patient_detail(self):
        other = User.objects.create_user(username="other@example.com", email="other@example.com", password="x")
        patient = Patient.objects.create(created_by=other, name="Not Mine", age=30, gender="F")

        resp = self.client.get(f"/api/patients/{patient.id}/")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_update_and_delete_patient(self):
        create = self.client.post(
            "/api/patients/", {"name": "John Doe", "age": 45, "gender": "M", "address": "Blr"}
        )
        patient_id = create.data["id"]

        update = self.client.put(
            f"/api/patients/{patient_id}/",
            {"name": "John Doe Jr.", "age": 46, "gender": "M", "address": "Blr"},
        )
        self.assertEqual(update.status_code, status.HTTP_200_OK)
        self.assertEqual(update.data["name"], "John Doe Jr.")

        delete = self.client.delete(f"/api/patients/{patient_id}/")
        self.assertEqual(delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Patient.objects.filter(id=patient_id).exists())


class DoctorTests(AuthenticatedAPITestCase):
    def test_create_and_list_doctor(self):
        resp = self.client.post(
            "/api/doctors/", {"name": "Dr. Smith", "specialization": "Cardiology"}
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

        resp = self.client.get("/api/doctors/")
        self.assertEqual(len(resp.data), 1)

    def test_all_users_see_all_doctors(self):
        Doctor.objects.create(created_by=self.user, name="Dr. A", specialization="ENT")
        other = User.objects.create_user(username="other@example.com", email="other@example.com", password="x")
        self.client.credentials()
        self.client.post(
            "/api/auth/login/", {"email": "other@example.com", "password": "x"}
        )
        login = self.client.post(
            "/api/auth/login/", {"email": "other@example.com", "password": "x"}
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")

        resp = self.client.get("/api/doctors/")
        self.assertEqual(len(resp.data), 1)


class MappingTests(AuthenticatedAPITestCase):
    def setUp(self):
        super().setUp()
        self.patient = Patient.objects.create(
            created_by=self.user, name="John Doe", age=45, gender="M"
        )
        self.doctor = Doctor.objects.create(
            created_by=self.user, name="Dr. Smith", specialization="Cardiology"
        )

    def test_create_mapping(self):
        resp = self.client.post(
            "/api/mappings/", {"patient": self.patient.id, "doctor": self.doctor.id}
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            PatientDoctorMapping.objects.filter(patient=self.patient, doctor=self.doctor).exists()
        )

    def test_duplicate_mapping_rejected(self):
        self.client.post("/api/mappings/", {"patient": self.patient.id, "doctor": self.doctor.id})
        resp = self.client.post(
            "/api/mappings/", {"patient": self.patient.id, "doctor": self.doctor.id}
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_map_another_users_patient(self):
        other = User.objects.create_user(username="other@example.com", email="other@example.com", password="x")
        other_patient = Patient.objects.create(created_by=other, name="Not Mine", age=30, gender="F")

        resp = self.client.post(
            "/api/mappings/", {"patient": other_patient.id, "doctor": self.doctor.id}
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_get_doctors_for_patient(self):
        self.client.post("/api/mappings/", {"patient": self.patient.id, "doctor": self.doctor.id})
        resp = self.client.get(f"/api/mappings/{self.patient.id}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["doctor_name"], "Dr. Smith")

    def test_delete_mapping(self):
        create = self.client.post(
            "/api/mappings/", {"patient": self.patient.id, "doctor": self.doctor.id}
        )
        mapping_id = create.data["id"]

        delete = self.client.delete(f"/api/mappings/{mapping_id}/")
        self.assertEqual(delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(PatientDoctorMapping.objects.filter(id=mapping_id).exists())
