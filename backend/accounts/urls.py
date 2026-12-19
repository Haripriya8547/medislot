from django.urls import path

from .views import (
GenerateOTPView,
VerifyOTPView,
RegisterView,
LoginPageView,
PatientDashboardView,
DoctorDashboardView,
AdminDashboardView,
DoctorApprovalView,
DoctorSearchPageView,
PatientAppointmentHistoryView,
)
 

urlpatterns = [
path('generate-otp/', GenerateOTPView.as_view(), name='generate-otp'),
path('verify-otp/', VerifyOTPView.as_view(), name='verify-otp'),
path('register/', RegisterView.as_view(), name='register'),
path('login/', LoginPageView.as_view(), name='login'),
path('patient/dashboard/', PatientDashboardView.as_view(), name='patient-dashboard'),
path('doctor/dashboard/', DoctorDashboardView.as_view(), name='doctor-dashboard'),
path('admin/dashboard/', AdminDashboardView.as_view(), name='admin-dashboard'),
path('admin/approve-doctor/<int:user_id>/',DoctorApprovalView.as_view(),name='approve-doctor'),
path('patient/doctors/',DoctorSearchPageView.as_view(),name='doctor-search'),
path('patient/appointment-history/',PatientAppointmentHistoryView.as_view(), name='patient-appointment-history'),
]