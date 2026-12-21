
from django.utils import timezone
from rest_framework import serializers
from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):

    patient_username = serializers.CharField(
        source='patient.username',
        read_only=True
    )

    doctor_username = serializers.CharField(
        source='doctor.user.username',
        read_only=True
    )

    class Meta:
        model = Appointment

        fields = [
            'id',
            'patient',
            'patient_username',
            'doctor',
            'doctor_username',
            'appointment_date',
            'appointment_time',
            'reason',
            'status',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'patient',
            'status',
            'created_at',
        ]

    def validate(self, attrs):

        doctor = attrs.get(
            'doctor',
            getattr(self.instance, 'doctor', None)
        )

        date = attrs.get(
            'appointment_date',
            getattr(self.instance, 'appointment_date', None)
        )

        time = attrs.get(
            'appointment_time',
            getattr(self.instance, 'appointment_time', None)
        )

        if date and date < timezone.localdate():
            raise serializers.ValidationError({
                'appointment_date': 'Appointment date cannot be in the past.'
            })

        if doctor and date and time:

            day_name = date.strftime('%A').upper()

            is_available = doctor.availability.filter(
                day=day_name,
                start_time__lte=time,
                end_time__gt=time
            ).exists()

            if not is_available:
                raise serializers.ValidationError(
                    'Doctor is not available at the selected date and time.'
                )

            conflict = Appointment.objects.filter(
                doctor=doctor,
                appointment_date=date,
                appointment_time=time
            ).exclude(status='CANCELLED')

            if self.instance:
                conflict = conflict.exclude(
                    pk=self.instance.pk
                )

            if conflict.exists():
                raise serializers.ValidationError(
                    'This time slot is already booked for this doctor.'
                )

        return attrs
