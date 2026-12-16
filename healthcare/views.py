from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Doctor, Patient, PatientDoctorMapping
from .permissions import IsOwner
from .serializers import (
    DoctorSerializer,
    PatientDoctorMappingSerializer,
    PatientSerializer,
    RegisterSerializer,
)


# --- Auth -----------------------------------------------------------------

class RegisterView(generics.CreateAPIView):
    permission_classes = (AllowAny,)
    serializer_class = RegisterSerializer


class LoginView(generics.GenericAPIView):
    """Logs a user in with email + password and returns a JWT pair.

    djangorestframework-simplejwt's built-in TokenObtainPairView expects
    a "username" field by default; this wraps it so the API matches the
    spec's "email" field instead.
    """

    permission_classes = (AllowAny,)

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        if not email or not password:
            return Response(
                {"detail": "Both email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from django.contrib.auth import authenticate

        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            }
        )


# --- Patients ---------------------------------------------------------------

class PatientListCreateView(generics.ListCreateAPIView):
    serializer_class = PatientSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Patient.objects.filter(created_by=self.request.user).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class PatientDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PatientSerializer
    permission_classes = (IsAuthenticated, IsOwner)
    queryset = Patient.objects.all()


# --- Doctors ------------------------------------------------------------

class DoctorListCreateView(generics.ListCreateAPIView):
    """Any authenticated user can see every doctor; creation is still
    attributed to the creator for auditing."""

    serializer_class = DoctorSerializer
    permission_classes = (IsAuthenticated,)
    queryset = Doctor.objects.all().order_by("name")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class DoctorDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = DoctorSerializer
    permission_classes = (IsAuthenticated,)
    queryset = Doctor.objects.all()


# --- Patient-Doctor mappings ----------------------------------------------

class MappingListCreateView(generics.ListCreateAPIView):
    serializer_class = PatientDoctorMappingSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        # A user should only see mappings for patients they own.
        return PatientDoctorMapping.objects.filter(
            patient__created_by=self.request.user
        ).order_by("-assigned_at")


class MappingByPatientOrIdView(generics.GenericAPIView):
    """Two spec'd endpoints share this one URL shape (/api/mappings/<id>/),
    distinguished by HTTP method:
      - GET    /api/mappings/<patient_id>/  -> every doctor assigned to that patient
      - DELETE /api/mappings/<id>/          -> remove that mapping (id is the mapping's own pk)
    """

    serializer_class = PatientDoctorMappingSerializer
    permission_classes = (IsAuthenticated,)

    def get(self, request, pk):
        mappings = PatientDoctorMapping.objects.filter(
            patient_id=pk, patient__created_by=request.user
        ).order_by("-assigned_at")
        serializer = self.get_serializer(mappings, many=True)
        return Response(serializer.data)

    def delete(self, request, pk):
        mapping = generics.get_object_or_404(
            PatientDoctorMapping.objects.filter(patient__created_by=request.user), pk=pk
        )
        mapping.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
