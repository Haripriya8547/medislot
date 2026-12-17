
from django.urls import path
from .views import (
    AppointmentListCreateView,
    AppointmentDetailView,
    BookAppointmentPageView,
    CancelAppointmentView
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

]
