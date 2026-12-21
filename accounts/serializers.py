
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password]
    )

    role = serializers.ChoiceField(
        choices=[
            ('PATIENT', 'Patient'),
            ('DOCTOR', 'Doctor'),
        ],
        required=True
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'password',
            'phone',
            'role'
        ]

        read_only_fields = ['id']

    def validate_email(self, value):
        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                'This email is already registered.'
            )

        return value

    def create(self, validated_data):

        password = validated_data.pop('password')
        role = validated_data['role']

        user = User.objects.create_user(
            password=password,
            is_active=(role == 'PATIENT'),
            **validated_data
        )

        return user
