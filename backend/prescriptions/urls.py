
from django.urls import path

from .views import (
    PrescriptionListCreateView,
    PrescriptionDetailView,
     DoctorAddPrescriptionView,
    PatientPrescriptionListView,

)

urlpatterns = [

    path(
        '',
        PrescriptionListCreateView.as_view(),
        name='prescription-list-create'
    ),

    path(
        '<int:pk>/',
        PrescriptionDetailView.as_view(),
        name='prescription-detail'
    ),
      path(
        'add/<int:appointment_id>/',
        DoctorAddPrescriptionView.as_view(),
        name='add-prescription'
    ),

    path(
        'history/',
        PatientPrescriptionListView.as_view(),
        name='prescription-history'
    ),


]
