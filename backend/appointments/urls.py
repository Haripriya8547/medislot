
from django.urls import path
from .views import (
    AppointmentListCreateView,
    AppointmentDetailView,
    BookAppointmentPageView,
    CancelAppointmentView,
    DoctorAppointmentStatusView
)

urlpatterns = [

    path(
        'book/<int:doctor_id>/',
        BookAppointmentPageView.as_view(),
        name='book-appointment'
    ),

    path(
        '',
        AppointmentListCreateView.as_view(),
        name='appointment-list-create'
    ),

    path(
        '<int:pk>/',
        AppointmentDetailView.as_view(),
        name='appointment-detail'
    ),

    path(
    'cancel/<int:pk>/',
    CancelAppointmentView.as_view(),
    name='cancel-appointment'
),

path(
    'doctor/update-status/<int:appointment_id>/',
    DoctorAppointmentStatusView.as_view(),
    name='doctor-update-appointment'
),

]
