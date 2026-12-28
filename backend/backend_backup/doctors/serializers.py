
from rest_framework import serializers
from .models import Doctor, DoctorAvailability


class DoctorSerializer(serializers.ModelSerializer):

    username = serializers.CharField(
        source='user.username',
        read_only=True
    )

    class Meta:
        model = Doctor

        fields = [
            'id',
            'user',
            'username',
            'specialization',
            'qualification',
            'experience',
            'hospital',
            'consultation_fee'
        ]


class DoctorAvailabilitySerializer(serializers.ModelSerializer):

    doctor_name = serializers.CharField(
        source='doctor.user.username',
        read_only=True
    )

    class Meta:
        model = DoctorAvailability

        fields = [
            'id',
            'doctor',
            'doctor_name',
            'day',
            'start_time',
            'end_time'
        ]

    def validate(self, attrs):

        start_time = attrs.get(
            'start_time',
            getattr(self.instance, 'start_time', None)
        )

        end_time = attrs.get(
            'end_time',
            getattr(self.instance, 'end_time', None)
        )

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError(
                'End time must be later than start time.'
            )

        return attrs
