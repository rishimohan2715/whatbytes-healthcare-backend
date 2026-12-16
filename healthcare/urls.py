from django.urls import path

from . import views

urlpatterns = [
    # Auth
    path("auth/register/", views.RegisterView.as_view(), name="register"),
    path("auth/login/", views.LoginView.as_view(), name="login"),

    # Patients
    path("patients/", views.PatientListCreateView.as_view(), name="patient-list-create"),
    path("patients/<int:pk>/", views.PatientDetailView.as_view(), name="patient-detail"),

    # Doctors
    path("doctors/", views.DoctorListCreateView.as_view(), name="doctor-list-create"),
    path("doctors/<int:pk>/", views.DoctorDetailView.as_view(), name="doctor-detail"),

    # Patient-doctor mappings
    path("mappings/", views.MappingListCreateView.as_view(), name="mapping-list-create"),
    path(
        "mappings/<int:pk>/",
        views.MappingByPatientOrIdView.as_view(),
        name="mapping-by-patient-or-id",
    ),
]
