
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied

from .models import Prescription
from .serializers import PrescriptionSerializer


class PrescriptionListCreateView(generics.ListCreateAPIView):

    serializer_class = PrescriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        user = self.request.user

        queryset = Prescription.objects.select_related(
            'appointment',
            'doctor',
            'patient'
        )

        if user.role == 'ADMIN' or user.is_staff:
            return queryset

        elif user.role == 'DOCTOR':
            return queryset.filter(doctor=user)

        return queryset.filter(patient=user)

    def perform_create(self, serializer):

        user = self.request.user

        if user.role != 'DOCTOR':
            raise PermissionDenied(
                'Only doctors can create prescriptions.'
            )

        appointment = serializer.validated_data['appointment']

        if appointment.doctor.user != user:
            raise PermissionDenied(
                'You can only prescribe for your own appointments.'
            )

        if appointment.status != 'COMPLETED':
            raise PermissionDenied(
                'Prescription can only be created after consultation.'
            )

        serializer.save(
            doctor=user,
            patient=appointment.patient
        )


class PrescriptionDetailView(generics.RetrieveAPIView):

    serializer_class = PrescriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        user = self.request.user

        queryset = Prescription.objects.select_related(
            'appointment',
            'doctor',
            'patient'
        )

        if user.role == 'ADMIN' or user.is_staff:
            return queryset

        elif user.role == 'DOCTOR':
            return queryset.filter(doctor=user)

        return queryset.filter(patient=user)
