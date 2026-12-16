
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import User, EmailOTP
from .serializers import UserSerializer

from django.contrib.auth import authenticate, login
from django.shortcuts import render, redirect

from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.shortcuts import render, redirect

from django.db.models import Q
from django.utils import timezone

from appointments.models import Appointment
from doctors.models import Doctor
from prescriptions.models import Prescription


class GenerateOTPView(APIView):

    authentication_classes = []
    permission_classes = []

    def post(self, request):

        email = request.data.get('email', '')

        if not isinstance(email, str):
            return Response(
                {'error': 'Invalid email address.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        email = email.strip().lower()

        try:
            validate_email(email)
        except ValidationError:
            return Response(
                {'error': 'Please enter a valid email address.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(email__iexact=email).exists():
            return Response(
                {'error': 'This email is already registered.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        otp = f"{secrets.randbelow(1000000):06d}"

        expires_at = timezone.now() + timedelta(minutes=5)

        # Invalidate previous unused registration OTPs
        EmailOTP.objects.filter(
            email__iexact=email,
            purpose='REGISTER',
            is_used=False
        ).update(is_used=True)

        otp_record = EmailOTP.objects.create(
            email=email,
            otp_hash=make_password(otp),
            purpose='REGISTER',
            expires_at=expires_at
        )

        try:
            send_mail(
                subject='MediSlot Email Verification',
                message=f'Your MediSlot OTP is {otp}. It is valid for 5 minutes.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False
            )

        except Exception:
            otp_record.is_used = True
            otp_record.save(update_fields=['is_used'])

            return Response(
                {'error': 'Unable to send OTP. Please try again.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response(
            {'message': 'OTP sent successfully. Please check your email.'},
            status=status.HTTP_200_OK
        )


class VerifyOTPView(APIView):

    authentication_classes = []
    permission_classes = []

    def post(self, request):

        email = request.data.get('email', '')
        otp = request.data.get('otp', '')

        if not isinstance(email, str) or not isinstance(otp, str):
            return Response(
                {'error': 'Invalid email or OTP.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        email = email.strip().lower()
        otp = otp.strip()

        if not email or not otp:
            return Response(
                {'error': 'Email and OTP are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not otp.isdigit() or len(otp) != 6:
            return Response(
                {'error': 'OTP must contain exactly 6 digits.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        otp_record = EmailOTP.objects.filter(
            email__iexact=email,
            purpose='REGISTER',
            is_used=False
        ).order_by('-created_at').first()

        if not otp_record:
            return Response(
                {'error': 'OTP not found. Please request a new OTP.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if otp_record.expires_at <= timezone.now():
            otp_record.is_used = True
            otp_record.save(update_fields=['is_used'])

            return Response(
                {'error': 'OTP has expired. Please request a new OTP.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not check_password(otp, otp_record.otp_hash):
            return Response(
                {'error': 'Incorrect OTP.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        otp_record.is_verified = True
        otp_record.save(update_fields=['is_verified'])

        return Response(
            {'message': 'Email verified successfully. You can now register.'},
            status=status.HTTP_200_OK
        )


class RegisterView(generics.CreateAPIView):

    queryset = User.objects.all()
    serializer_class = UserSerializer
    authentication_classes = []
    permission_classes = []

    def create(self, request, *args, **kwargs):

        email = request.data.get('email', '')

        if not isinstance(email, str) or not email.strip():
            return Response(
                {'error': 'Email is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        email = email.strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            return Response(
                {'error': 'This email is already registered.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Ensure the registration email is the verified email
        if serializer.validated_data['email'].lower() != email:
            return Response(
                {'error': 'Registration email does not match verified email.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():

            otp_record = EmailOTP.objects.select_for_update().filter(
                email__iexact=email,
                purpose='REGISTER',
                is_verified=True,
                is_used=False,
                registration_completed=False,
                expires_at__gt=timezone.now()
            ).order_by('-created_at').first()

            if not otp_record:
                return Response(
                    {'error': 'Please verify your email using OTP first.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            user = serializer.save()

            # Mark OTP as completed so it cannot be reused
            otp_record.is_used = True
            otp_record.registration_completed = True
            otp_record.save(
                update_fields=['is_used', 'registration_completed']
            )

            # Invalidate any other unused registration OTPs for this email
            EmailOTP.objects.filter(
                email__iexact=email,
                purpose='REGISTER',
                is_used=False
            ).update(is_used=True)

        return Response(
            {
                'message': 'Registration successful.',
                'user': UserSerializer(user).data
            },
            status=status.HTTP_201_CREATED
        )

class LoginPageView(APIView):

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return render(request, 'accounts/login.html')

    def post(self, request):

        username = request.data.get('username')
        password = request.data.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            if user.role == 'PATIENT':
                login(request, user)
                return redirect('patient-dashboard')

            elif user.role == 'DOCTOR':
                if not user.is_active:
                    return render(request, 'accounts/login.html', {
                        'error': 'Your doctor account is waiting for admin approval.'
                    })

                login(request, user)
                return redirect('doctor-dashboard')

            elif user.role == 'ADMIN':
                login(request, user)
                return redirect('admin-dashboard')

        return render(request, 'accounts/login.html', {
            'error': 'Invalid username or password.'
        })

        from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator



@method_decorator(login_required(login_url='login'), name='dispatch')
class PatientDashboardView(APIView):

    def get(self, request):

        if request.user.role != 'PATIENT':
            return redirect('login')

        patient_appointments = Appointment.objects.filter(
            patient=request.user
        ).select_related(
            'doctor',
            'doctor__user'
        )

        today = timezone.localdate()

        context = {
            'appointments': patient_appointments.order_by(
                '-appointment_date',
                '-appointment_time'
            )[:5],

            'upcoming_count': patient_appointments.filter(
                appointment_date__gte=today,
                status__in=['PENDING', 'CONFIRMED']
            ).count(),

            'completed_count': patient_appointments.filter(
                status='COMPLETED'
            ).count(),

            'prescriptions_count': Prescription.objects.filter(
                patient=request.user
            ).count(),

            'doctors_count': Doctor.objects.filter(
                user__is_active=True
            ).count(),
        }

        return render(
            request,
            'patient/dashboard.html',
            context
        )

@method_decorator(login_required(login_url='login'), name='dispatch')
class DoctorDashboardView(APIView):

    def get(self, request):
        if request.user.role != 'DOCTOR':
            return redirect('login')

        return render(request, 'doctor/dashboard.html')


@method_decorator(login_required(login_url='login'), name='dispatch')
class AdminDashboardView(APIView):

    def get(self, request):
        if request.user.role != 'ADMIN':
            return redirect('login')

        return render(request, 'admin/dashboard.html')

       

@method_decorator(login_required(login_url='login'), name='dispatch')
class DoctorSearchPageView(APIView):

    def get(self, request):

        if request.user.role != 'PATIENT':
            return redirect('login')

        query = request.GET.get('q', '').strip()

        doctors = Doctor.objects.filter(
            user__is_active=True
        ).select_related('user')

        if query:
            doctors = doctors.filter(
                Q(user__username__icontains=query) |
                Q(specialization__icontains=query) |
                Q(hospital__icontains=query)
            )

        context = {
            'doctors': doctors,
            'query': query,
        }

        return render(request, 'doctors/search.html', context)
    def get(self, request):
        if request.user.role != 'PATIENT':
            return redirect('login')

        query = request.GET.get('q', '').strip()

        doctors = Doctor.objects.filter(
            user__is_active=True
        ).select_related('user')

        if query:
            doctors = doctors.filter(
                Q(user__username__icontains=query) |
                Q(specialization__icontains=query) |
                Q(hospital__icontains=query)
            )

        context = {
            'doctors': doctors,
            'query': query,
        }

        return render(request, 'doctors/search.html', context)