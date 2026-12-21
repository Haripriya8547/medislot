from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from .models import Prescription
from .serializers import PrescriptionSerializer
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views import View
from appointments.models import Appointment
from .forms import PrescriptionForm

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

class DoctorAddPrescriptionView(LoginRequiredMixin, View):

    login_url = 'login'

    def get(self, request, appointment_id):

        if request.user.role != 'DOCTOR':
            return redirect('login')

        appointment = get_object_or_404(
            Appointment.objects.select_related('patient', 'doctor__user'),
            id=appointment_id,
            doctor__user=request.user,
            status='COMPLETED'
        )

        if Prescription.objects.filter(appointment=appointment).exists():
            messages.warning(request, 'Prescription already exists.')
            return redirect('doctor-dashboard')

        form = PrescriptionForm()

        return render(request, 'prescriptions/add_prescription.html', {
            'form': form,
            'appointment': appointment,
        })

    def post(self, request, appointment_id):

        if request.user.role != 'DOCTOR':
            return redirect('login')

        appointment = get_object_or_404(
            Appointment,
            id=appointment_id,
            doctor__user=request.user,
            status='COMPLETED'
        )

        if Prescription.objects.filter(appointment=appointment).exists():
            messages.warning(request, 'Prescription already exists.')
            return redirect('doctor-dashboard')

        form = PrescriptionForm(request.POST)

        if form.is_valid():
            prescription = form.save(commit=False)
            prescription.appointment = appointment
            prescription.doctor = request.user
            prescription.patient = appointment.patient
            prescription.save()

            messages.success(request, 'Prescription added successfully!')
            return redirect('doctor-dashboard')

        return render(request, 'prescriptions/add_prescription.html', {
            'form': form,
            'appointment': appointment,
        })


class PatientPrescriptionListView(LoginRequiredMixin, View):

    login_url = 'login'

    def get(self, request):

        if request.user.role != 'PATIENT':
            return redirect('login')

        prescriptions = Prescription.objects.filter(
            patient=request.user
        ).select_related(
            'doctor',
            'appointment'
        ).order_by('-created_at')

        return render(
            request,
            'prescriptions/prescription_history.html',
            {'prescriptions': prescriptions}
        )
