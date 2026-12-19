
from django.urls import path

from .views import (
    DoctorListCreateView,
    DoctorDetailView,
    AvailabilityListCreateView,
    AvailabilityDetailView,
    AddAvailabilityView,
    DoctorSearchPageView,
    EditAvailabilityView,
DeleteAvailabilityView,
EditDoctorProfileView
)

urlpatterns = [

    path(
        '',
        DoctorListCreateView.as_view(),
        name='doctor-list-create'
    ),

    path(
        '<int:pk>/',
        DoctorDetailView.as_view(),
        name='doctor-detail'
    ),

    path(
        'availability/add/',
        AddAvailabilityView.as_view(),
        name='add-availability'
    ),

    path(
        'availability/',
        AvailabilityListCreateView.as_view(),
        name='availability-list-create'
    ),

    path(
        'availability/<int:pk>/',
        AvailabilityDetailView.as_view(),
        name='availability-detail'
    ),

    path(
        'search/',
        DoctorSearchPageView.as_view(),
        name='doctor-search'
    ),
    path(
    'availability/edit/<int:availability_id>/',
    EditAvailabilityView.as_view(),
    name='edit-availability'
),

path(
    'availability/delete/<int:availability_id>/',
    DeleteAvailabilityView.as_view(),
    name='delete-availability'
),
path(
    'profile/edit/',
    EditDoctorProfileView.as_view(),
    name='edit-doctor-profile'
),
]
