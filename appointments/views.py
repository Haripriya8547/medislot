
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.contrib import messages
from django.utils import timezone
from django.http import HttpResponseForbidden
from datetime import date, time
from .models import Appointment
from .serializers import AppointmentSerializer
from doctors.models import Doctor, DoctorAvailability
from django.shortcuts import get_object_or_404, redirect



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




class BookAppointmentPageView(LoginRequiredMixin, View):

    login_url = 'login'

    def get(self, request, doctor_id):

        if request.user.role != 'PATIENT':
            return redirect('login')

        doctor = get_object_or_404(
            Doctor,
            id=doctor_id,
            user__is_active=True
        )

        return render(
            request,
            'appointments/book_appointment.html',
            {'doctor': doctor}
        )

    def post(self, request, doctor_id):

        if request.user.role != 'PATIENT':
            return redirect('login')

        doctor = get_object_or_404(
            Doctor,
            id=doctor_id,
            user__is_active=True
        )

        try:
            appointment_date = date.fromisoformat(
                request.POST.get('appointment_date', '')
            )

            appointment_time = time.fromisoformat(
                request.POST.get('appointment_time', '')
            )

        except ValueError:
            messages.error(
                request,
                'Please enter a valid date and time.'
            )
            return render(
                request,
                'appointments/book_appointment.html',
                {'doctor': doctor}
            )

        if appointment_date < timezone.localdate():
            messages.error(
                request,
                'Please select a future date.'
            )
            return render(
                request,
                'appointments/book_appointment.html',
                {'doctor': doctor}
            )

        day = appointment_date.strftime('%A').upper()

        availability = DoctorAvailability.objects.filter(
            doctor=doctor,
            day=day,
            start_time__lte=appointment_time,
            end_time__gt=appointment_time
        ).exists()

        if not availability:
            messages.error(
                request,
                'Doctor is not available at this date and time.'
            )
            return render(
                request,
                'appointments/book_appointment.html',
                {'doctor': doctor}
            )

        already_booked = Appointment.objects.filter(
            doctor=doctor,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            status__in=['PENDING', 'CONFIRMED']
        ).exists()

        if already_booked:
            messages.error(
                request,
                'This time slot is already booked.'
            )
            return render(
                request,
                'appointments/book_appointment.html',
                {'doctor': doctor}
            )

        Appointment.objects.create(
            patient=request.user,
            doctor=doctor,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            reason=request.POST.get('reason', ''),
            status='PENDING'
        )

        messages.success(
            request,
            'Appointment booked successfully!'
        )

        return redirect('patient-dashboard')



class CancelAppointmentView(LoginRequiredMixin, View):

    login_url = 'login'

    def post(self, request, pk):

        appointment = get_object_or_404(
            Appointment.objects.select_related(
                'patient',
                'doctor',
                'doctor__user'
            ),
            pk=pk
        )

        user = request.user

        if user.role == 'PATIENT':

            allowed = appointment.patient_id == user.id

    
        elif user.role == 'DOCTOR':

            allowed = appointment.doctor.user_id == user.id

        else:

            allowed = False

        if not allowed:

            return HttpResponseForbidden(
                'You are not allowed to cancel this appointment.'
            )

        if appointment.status not in ['PENDING', 'CONFIRMED']:

            messages.error(
                request,
                'This appointment cannot be cancelled.'
            )

        else:

            appointment.status = 'CANCELLED'

            appointment.save(
                update_fields=['status']
            )

            messages.success(
                request,
                'Appointment cancelled successfully!'
            )

        if user.role == 'PATIENT':

            return redirect('patient-dashboard')

        return redirect('doctor-dashboard')

class DoctorAppointmentStatusView(LoginRequiredMixin, View):

    login_url = 'login'

    def post(self, request, appointment_id):

        if request.user.role != 'DOCTOR':
            return redirect('login')

        doctor = get_object_or_404(
            Doctor,
            user=request.user
        )

        appointment = get_object_or_404(
            Appointment,
            id=appointment_id,
            doctor=doctor
        )

        new_status = request.POST.get('status')

        allowed_statuses = [
            'CONFIRMED',
            'CANCELLED',
            'COMPLETED'
        ]

        if new_status not in allowed_statuses:
            messages.error(request, "Invalid appointment status.")
            return redirect('doctor-dashboard')

        if appointment.status != 'PENDING' and not (
            appointment.status == 'CONFIRMED'
            and new_status == 'COMPLETED'
        ):
            messages.error(request, "This appointment cannot be updated.")
            return redirect('doctor-dashboard')

        appointment.status = new_status
        appointment.save()

        messages.success(
            request,
            f"Appointment {new_status.lower()} successfully!"
        )

        return redirect('doctor-dashboard')