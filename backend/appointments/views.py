
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied

from .models import Appointment
from .serializers import AppointmentSerializer


class AppointmentListCreateView(generics.ListCreateAPIView):

    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    filterset_fields = ['status', 'appointment_date', 'doctor']
    ordering_fields = [
        'appointment_date',
        'appointment_time',
        'created_at'
    ]

    ordering = ['-appointment_date', '-appointment_time']

    def get_queryset(self):

        user = self.request.user

        queryset = Appointment.objects.select_related(
            'patient',
            'doctor',
            'doctor__user'
        )

        if user.role == 'ADMIN' or user.is_staff:
            return queryset

        elif user.role == 'DOCTOR':
            return queryset.filter(doctor__user=user)

        return queryset.filter(patient=user)

    def perform_create(self, serializer):

        if self.request.user.role != 'PATIENT':
            raise PermissionDenied(
                'Only patients can book appointments.'
            )

        serializer.save(patient=self.request.user)


class AppointmentDetailView(generics.RetrieveUpdateDestroyAPIView):

    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        user = self.request.user

        queryset = Appointment.objects.select_related(
            'patient',
            'doctor',
            'doctor__user'
        )

        if user.role == 'ADMIN' or user.is_staff:
            return queryset

        elif user.role == 'DOCTOR':
            return queryset.filter(doctor__user=user)

        return queryset.filter(patient=user)

    def update(self, request, *args, **kwargs):

        user = request.user

        if user.role != 'ADMIN' and not user.is_staff:
            raise PermissionDenied(
                'Only admin can edit appointment details.'
            )

        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):

        user = request.user

        if user.role != 'ADMIN' and not user.is_staff:
            raise PermissionDenied(
                'Only admin can delete appointments.'
            )

        return super().destroy(request, *args, **kwargs)
