from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Doctor, Patient, PatientDoctorMapping

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ("id", "name", "email", "password")

    # The built-in User model has first_name/last_name, not a single
    # "name" field, but the assignment spec asks for name/email/password.
    # We expose "name" here and map it onto first_name under the hood,
    # using email as the username so login can happen by email.
    name = serializers.CharField(write_only=True)

    def create(self, validated_data):
        name = validated_data.pop("name")
        email = validated_data["email"]
        password = validated_data.pop("password")
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError({"email": "A user with this email already exists."})
        user = User.objects.create_user(
            username=email, email=email, first_name=name, password=password
        )
        return user

    def to_representation(self, instance):
        return {"id": instance.id, "name": instance.first_name, "email": instance.email}


class DoctorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Doctor
        fields = ("id", "name", "specialization", "email", "phone_number", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")


class PatientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Patient
        fields = ("id", "name", "age", "gender", "address", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_age(self, value):
        if value < 0 or value > 150:
            raise serializers.ValidationError("Age must be between 0 and 150.")
        return value


class PatientDoctorMappingSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.name", read_only=True)
    doctor_name = serializers.CharField(source="doctor.name", read_only=True)

    class Meta:
        model = PatientDoctorMapping
        fields = ("id", "patient", "doctor", "patient_name", "doctor_name", "assigned_at")
        read_only_fields = ("id", "assigned_at")

    def validate_patient(self, value):
        request = self.context["request"]
        if value.created_by_id != request.user.id:
            raise serializers.ValidationError(
                "You can only assign doctors to patients you created."
            )
        return value

    def validate(self, attrs):
        patient = attrs.get("patient")
        doctor = attrs.get("doctor")
        if PatientDoctorMapping.objects.filter(patient=patient, doctor=doctor).exists():
            raise serializers.ValidationError(
                "This doctor is already assigned to this patient."
            )
        return attrs
