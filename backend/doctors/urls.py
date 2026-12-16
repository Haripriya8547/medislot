
from django.urls import path

from .views import (
    DoctorListCreateView,
    DoctorDetailView,
    AvailabilityListCreateView,
    AvailabilityDetailView,
    DoctorSearchPageView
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

]
