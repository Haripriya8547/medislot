
from rest_framework import serializers
from .models import Prescription


class PrescriptionSerializer(serializers.ModelSerializer):

    doctor_name = serializers.CharField(
        source='doctor.username',
        read_only=True
    )

    patient_name = serializers.CharField(
        source='patient.username',
        read_only=True
    )

    class Meta:
        model = Prescription

        fields = [
            'id',
            'appointment',
            'doctor',
            'doctor_name',
            'patient',
            'patient_name',
            'diagnosis',
            'medicines',
            'instructions',
            'prescribed_date',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'doctor',
            'patient',
            'prescribed_date',
            'created_at',
        ]
