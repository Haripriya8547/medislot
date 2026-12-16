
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

        doctors = Doctor.objects.select_related(
            'user'
        ).filter(user__is_active=True)

        context = {
            'doctors': doctors
        }

        return render(
            request,
            'doctors/doctor_list.html',
            context
        )
