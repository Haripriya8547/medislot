import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.contrib.auth.password_validation import validate_password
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
from django.db.models import Q
from django.utils import timezone
from appointments.models import Appointment
from doctors.models import Doctor, DoctorAvailability
from prescriptions.models import Prescription
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from chat.models import Message
from django.contrib import messages
from .forms import PatientProfileForm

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


class VerifyResetOTPView(APIView):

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
            purpose='RESET_PASSWORD',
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
            {'message': 'OTP verified successfully.'},
            status=status.HTTP_200_OK
        )
class ResetPasswordView(APIView):

    authentication_classes = []
    permission_classes = []

    def post(self, request):

        email = request.data.get('email', '')
        new_password = request.data.get('new_password', '')
        confirm_password = request.data.get('confirm_password', '')

        if not all(isinstance(value, str) for value in [
            email, new_password, confirm_password
        ]):
            return Response(
                {'error': 'Invalid input.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        email = email.strip().lower()

        if not email or not new_password or not confirm_password:
            return Response(
                {'error': 'All fields are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_password != confirm_password:
            return Response(
                {'error': 'Passwords do not match.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            validate_password(new_password)
        except ValidationError as error:
            return Response(
                {'error': list(error.messages)},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():

            otp_record = EmailOTP.objects.select_for_update().filter(
                email__iexact=email,
                purpose='RESET_PASSWORD',
                is_verified=True,
                is_used=False,
                expires_at__gt=timezone.now()
            ).order_by('-created_at').first()

            if not otp_record:
                return Response(
                    {'error': 'Please verify your email using OTP first.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            user = User.objects.select_for_update().filter(
                email__iexact=email,
                is_active=True
            ).first()

            if not user:
                return Response(
                    {'error': 'Account not found or inactive.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            user.set_password(new_password)
            user.save(update_fields=['password'])

            otp_record.is_used = True
            otp_record.save(update_fields=['is_used'])

        return Response(
            {'message': 'Password reset successful. You can now login.'},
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

class GenerateResetOTPView(APIView):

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

        user = User.objects.filter(email__iexact=email).first()

        if not user:
            return Response(
                {'error': 'No account found with this email address.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if not user.is_active:
            return Response(
                {'error': 'This account is not active.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        otp = f"{secrets.randbelow(1000000):06d}"

        expires_at = timezone.now() + timedelta(minutes=5)

        EmailOTP.objects.filter(
            email__iexact=email,
            purpose='RESET_PASSWORD',
            is_used=False
        ).update(is_used=True)

        otp_record = EmailOTP.objects.create(
            email=email,
            otp_hash=make_password(otp),
            purpose='RESET_PASSWORD',
            expires_at=expires_at
        )

        try:
            send_mail(
                subject='MediSlot Password Reset OTP',
                message=f'Your password reset OTP is {otp}. It is valid for 5 minutes.',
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
            {'message': 'Password reset OTP sent successfully.'},
            status=status.HTTP_200_OK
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

            'unread_messages_count': Message.objects.filter(
    chat_room__appointment__patient=request.user,
    is_read=False
).exclude(
    sender=request.user
).count(),
        }

        return render(
            request,
            'patient/dashboard.html',
            context
        )
class PatientAppointmentHistoryView(LoginRequiredMixin, View):

    login_url = 'login'

    def get(self, request):

        if request.user.role != 'PATIENT':
            return redirect('login')

        appointments = Appointment.objects.filter(
            patient=request.user
        ).select_related(
            'doctor',
            'doctor__user'
        ).order_by(
            '-appointment_date',
            '-appointment_time'
        )

        context = {
            'appointments': appointments,

            'total_count': appointments.count(),

            'pending_count': appointments.filter(
                status='PENDING'
            ).count(),

            'confirmed_count': appointments.filter(
                status='CONFIRMED'
            ).count(),

            'completed_count': appointments.filter(
                status='COMPLETED'
            ).count(),

            'cancelled_count': appointments.filter(
                status='CANCELLED'
            ).count(),
        }

        return render(
            request,
            'patient/appointment_history.html',
            context
        )


@method_decorator(login_required(login_url='login'), name='dispatch')

class DoctorDashboardView(APIView):

    def get(self, request):

        if request.user.role != 'DOCTOR':
            return redirect('login')

        doctor = Doctor.objects.filter(
            user=request.user
        ).first()

        appointments = Appointment.objects.filter(
            doctor__user=request.user
        ).select_related(
            'patient', 'doctor', 'doctor__user'
        ).order_by(
            '-appointment_date', '-appointment_time'
        )

        availabilities = (
            DoctorAvailability.objects.filter(doctor=doctor)
            if doctor else DoctorAvailability.objects.none()
        )

        context = {
            'doctor': doctor,
            'appointments': appointments[:10],
            'total_appointments': appointments.count(),
            'pending_count': appointments.filter(status='PENDING').count(),
            'confirmed_count': appointments.filter(status='CONFIRMED').count(),
            'completed_count': appointments.filter(status='COMPLETED').count(),
            'availabilities': availabilities,
            'availability_days': DoctorAvailability.DAYS,
            'unread_messages_count': Message.objects.filter(
    chat_room__appointment__doctor__user=request.user,
    is_read=False
).exclude(
    sender=request.user
).count(),
        }

        return render(request, 'doctors/dashboard.html', context)



@method_decorator(login_required(login_url='login'), name='dispatch')


class AdminDashboardView(APIView):

    def get(self, request):
        if not request.user.is_authenticated or request.user.role != 'ADMIN':
            return redirect('login')

        # Doctors waiting for Admin approval
        pending_doctors = User.objects.filter(
            role='DOCTOR',
            is_active=False,
            doctor_profile__isnull=True
        ).order_by('-date_joined')

        # All registered patients
        patients = User.objects.filter(
            role='PATIENT'
        ).order_by('-date_joined')

        # All approved doctors (active and inactive)
        doctors = User.objects.filter(
            role='DOCTOR',
            doctor_profile__isnull=False
        ).order_by('-date_joined')

        context = {
            'pending_doctors': pending_doctors,
            'pending_count': pending_doctors.count(),

            'patients': patients,
            'patient_count': patients.count(),

            'doctors': doctors,
            'doctor_count': doctors.filter(is_active=True).count(),
        }

        return render(
            request,
            'admin/dashboard.html',
            context
        )



class PatientStatusUpdateView(APIView):

    def post(self, request, user_id):

        if not request.user.is_authenticated or request.user.role != 'ADMIN':
            return redirect('login')

        patient = User.objects.filter(
            id=user_id,
            role='PATIENT'
        ).first()

        if not patient:
            return redirect('admin-dashboard')

        action = request.POST.get('action')

        if action == 'deactivate':
            patient.is_active = False

        elif action == 'activate':
            patient.is_active = True

        else:
            return redirect('admin-dashboard')

        patient.save(update_fields=['is_active'])

        return redirect('admin-dashboard')


class DoctorStatusUpdateView(APIView):

    def post(self, request, user_id):

        if not request.user.is_authenticated or request.user.role != 'ADMIN':
            return redirect('login')

        doctor_user = User.objects.filter(
            id=user_id,
            role='DOCTOR'
        ).first()

        if not doctor_user:
            return redirect('admin-dashboard')

        # Only approved doctors can be managed here
        if not Doctor.objects.filter(user=doctor_user).exists():
            return redirect('admin-dashboard')

        action = request.POST.get('action')

        if action == 'deactivate':
            doctor_user.is_active = False

        elif action == 'activate':
            doctor_user.is_active = True

        else:
            return redirect('admin-dashboard')

        doctor_user.save(update_fields=['is_active'])

        return redirect('admin-dashboard')



@method_decorator(login_required(login_url='login'), name='dispatch')

class DoctorApprovalView(APIView):

    def get(self, request, user_id):

        if not request.user.is_authenticated or request.user.role != 'ADMIN':
            return redirect('login')

        doctor_user = User.objects.filter(
            id=user_id,
            role='DOCTOR',
            is_active=False,
            doctor_profile__isnull=True
        ).first()

        if not doctor_user:
            return redirect('admin-dashboard')

        return render(
            request,
            'admin/doctor_approval.html',
            {'doctor_user': doctor_user}
        )

    def post(self, request, user_id):

        if not request.user.is_authenticated or request.user.role != 'ADMIN':
            return redirect('login')

        doctor_user = User.objects.filter(
            id=user_id,
            role='DOCTOR',
            is_active=False,
            doctor_profile__isnull=True
        ).first()

        if not doctor_user:
            return redirect('admin-dashboard')

        specialization = request.POST.get('specialization', '').strip()
        qualification = request.POST.get('qualification', '').strip()
        experience = request.POST.get('experience', '')
        hospital = request.POST.get('hospital', '').strip()
        consultation_fee = request.POST.get('consultation_fee', '')

        if not all([
            specialization,
            qualification,
            experience,
            hospital,
            consultation_fee
        ]):
            return render(request, 'admin/doctor_approval.html', {
                'doctor_user': doctor_user,
                'error': 'Please fill all fields.'
            })

        try:
            experience = int(experience)
            consultation_fee = float(consultation_fee)

            if experience < 0 or consultation_fee < 0:
                raise ValueError

            with transaction.atomic():

                Doctor.objects.create(
                    user=doctor_user,
                    specialization=specialization,
                    qualification=qualification,
                    experience=experience,
                    hospital=hospital,
                    consultation_fee=consultation_fee
                )

                doctor_user.is_active = True
                doctor_user.save(update_fields=['is_active'])

        except (ValueError, TypeError):
            return render(request, 'admin/doctor_approval.html', {
                'doctor_user': doctor_user,
                'error': 'Enter valid experience and consultation fee.'
            })

        return redirect('admin-dashboard')
       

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


class PatientProfileView(LoginRequiredMixin, View):

    def get(self, request):

        if request.user.role != 'PATIENT':
            return redirect('login')

        form = PatientProfileForm(instance=request.user)

        return render(
            request,
            'patient/profile.html',
            {'form': form}
        )

    def post(self, request):

        if request.user.role != 'PATIENT':
            return redirect('login')

        form = PatientProfileForm(
            request.POST,
            instance=request.user
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Profile updated successfully!'
            )

            return redirect('patient-profile')

        return render(
            request,
            'patient/profile.html',
            {'form': form}
        )
