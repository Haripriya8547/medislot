
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied

from .models import Doctor, DoctorAvailability
from .serializers import (
    DoctorSerializer,
    DoctorAvailabilitySerializer
)
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.http import HttpResponseForbidden
from django.http import HttpResponse

from django.contrib import messages
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from .models import Doctor, DoctorAvailability
class DoctorListCreateView(generics.ListCreateAPIView):

    queryset = Doctor.objects.select_related('user')
    serializer_class = DoctorSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):

        if not (
            self.request.user.role == 'ADMIN'
            or self.request.user.is_staff
        ):
            raise PermissionDenied(
                'Only admin can add doctors.'
            )

        serializer.save()


class DoctorDetailView(generics.RetrieveUpdateDestroyAPIView):

    queryset = Doctor.objects.select_related('user')
    serializer_class = DoctorSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def update(self, request, *args, **kwargs):

        if not (
            request.user.role == 'ADMIN'
            or request.user.is_staff
        ):
            raise PermissionDenied(
                'Only admin can update doctor details.'
            )

        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):

        if not (
            request.user.role == 'ADMIN'
            or request.user.is_staff
        ):
            raise PermissionDenied(
                'Only admin can delete doctors.'
            )

        return super().destroy(request, *args, **kwargs)


class AvailabilityListCreateView(generics.ListCreateAPIView):

    queryset = DoctorAvailability.objects.select_related(
        'doctor',
        'doctor__user'
    )

    serializer_class = DoctorAvailabilitySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):

        if not (
            self.request.user.role == 'ADMIN'
            or self.request.user.is_staff
        ):
            raise PermissionDenied(
                'Only admin can add doctor availability.'
            )

        serializer.save()


class AvailabilityDetailView(generics.RetrieveUpdateDestroyAPIView):

    queryset = DoctorAvailability.objects.select_related(
        'doctor',
        'doctor__user'
    )

    serializer_class = DoctorAvailabilitySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def update(self, request, *args, **kwargs):

        if not (
            request.user.role == 'ADMIN'
            or request.user.is_staff
        ):
            raise PermissionDenied(
                'Only admin can update doctor availability.'
            )

        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):

        if not (
            request.user.role == 'ADMIN'
            or request.user.is_staff
        ):
            raise PermissionDenied(
                'Only admin can delete doctor availability.'
            )

        return super().destroy(request, *args, **kwargs)


class DoctorSearchPageView(LoginRequiredMixin, View):

    login_url = 'login'

    def get(self, request):

        if request.user.role != 'PATIENT':
            return HttpResponseForbidden(
                'Only patients can search doctors.'
            )

        doctors = Doctor.objects.select_related('user').filter(
            user__is_active=True
        )

        return render(
    request,
    'doctors/doctor_list.html',
    {'doctors': doctors}
)

class AddAvailabilityView(LoginRequiredMixin, View):

    login_url = 'login'

    def post(self, request):

        if request.user.role != 'DOCTOR':
            return redirect('login')

        doctor = Doctor.objects.filter(
            user=request.user
        ).first()

        if not doctor:
            messages.error(request, "Doctor profile not found.")
            return redirect('doctor-dashboard')

        day = request.POST.get('day')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')

        if not day or not start_time or not end_time:
            messages.error(request, "Please fill all fields.")
            return redirect('doctor-dashboard')

        if start_time >= end_time:
            messages.error(
                request,
                "End time must be after start time."
            )
            return redirect('doctor-dashboard')

        DoctorAvailability.objects.create(
            doctor=doctor,
            day=day,
            start_time=start_time,
            end_time=end_time
        )

        messages.success(
            request,
            "Availability added successfully!"
        )

        return redirect('doctor-dashboard')

class EditAvailabilityView(LoginRequiredMixin, View):

    login_url = 'login'

    def post(self, request, availability_id):

        if request.user.role != 'DOCTOR':
            return redirect('login')

        doctor = Doctor.objects.filter(user=request.user).first()

        if not doctor:
            messages.error(request, "Doctor profile not found.")
            return redirect('doctor-dashboard')

        slot = DoctorAvailability.objects.filter(
            id=availability_id,
            doctor=doctor
        ).first()

        if not slot:
            messages.error(request, "Availability not found.")
            return redirect('doctor-dashboard')

        day = request.POST.get('day')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')

        if not day or not start_time or not end_time:
            messages.error(request, "Please fill all fields.")
            return redirect('doctor-dashboard')

        if start_time >= end_time:
            messages.error(request, "End time must be after start time.")
            return redirect('doctor-dashboard')

        slot.day = day
        slot.start_time = start_time
        slot.end_time = end_time
        slot.save()

        messages.success(request, "Availability updated successfully!")

        return redirect('doctor-dashboard')

class DeleteAvailabilityView(LoginRequiredMixin, View):

    login_url = 'login'

    def post(self, request, availability_id):

        if request.user.role != 'DOCTOR':
            return redirect('login')

        doctor = Doctor.objects.filter(user=request.user).first()

        if not doctor:
            messages.error(request, "Doctor profile not found.")
            return redirect('doctor-dashboard')

        slot = DoctorAvailability.objects.filter(
            id=availability_id,
            doctor=doctor
        ).first()

        if not slot:
            messages.error(request, "Availability not found.")
            return redirect('doctor-dashboard')

        slot.delete()

        messages.success(request, "Availability deleted successfully!")

        return redirect('doctor-dashboard')

class EditDoctorProfileView(LoginRequiredMixin, View):

    login_url = 'login'

    def post(self, request):

        if request.user.role != 'DOCTOR':
            return redirect('login')

        doctor = Doctor.objects.filter(
            user=request.user
        ).first()

        if not doctor:
            messages.error(request, "Doctor profile not found.")
            return redirect('doctor-dashboard')

        specialization = request.POST.get('specialization')
        qualification = request.POST.get('qualification')
        experience = request.POST.get('experience')
        hospital = request.POST.get('hospital')
        consultation_fee = request.POST.get('consultation_fee')

        if not all([
            specialization,
            qualification,
            experience,
            hospital,
            consultation_fee
        ]):
            messages.error(request, "Please fill all fields.")
            return redirect('doctor-dashboard')

        try:
            experience = int(experience)
            consultation_fee = float(consultation_fee)

            if experience < 0 or consultation_fee < 0:
                raise ValueError

        except ValueError:
            messages.error(request, "Enter valid experience and fee.")
            return redirect('doctor-dashboard')

        doctor.specialization = specialization
        doctor.qualification = qualification
        doctor.experience = experience
        doctor.hospital = hospital
        doctor.consultation_fee = consultation_fee

        doctor.save()

        messages.success(
            request,
            "Doctor profile updated successfully!"
        )

        return redirect('doctor-dashboard')