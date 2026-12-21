
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    ROLE_CHOICES = [
        ('ADMIN', 'Admin'),
        ('DOCTOR', 'Doctor'),
        ('PATIENT', 'Patient'),
    ]

    phone = models.CharField(max_length=15, blank=True)

    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default='PATIENT'
    )

    def __str__(self):
        return self.username


class EmailOTP(models.Model):

    PURPOSE_CHOICES = [
        ('REGISTER', 'Register'),
        ('RESET_PASSWORD', 'Reset Password'),
    ]

    email = models.EmailField()
    otp_hash = models.CharField(max_length=128)

    purpose = models.CharField(
        max_length=20,
        choices=PURPOSE_CHOICES,
        default='REGISTER'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    registration_completed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.email} - {self.purpose}"