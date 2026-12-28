
from django import forms
from .models import User


class PatientProfileForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ['username', 'email', 'phone']

        widgets = {
            'username': forms.TextInput(attrs={
                'placeholder': 'Enter username'
            }),
            'email': forms.EmailInput(attrs={
                'placeholder': 'Enter email address'
            }),
            'phone': forms.TextInput(attrs={
                'placeholder': 'Enter phone number'
            }),
        }

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk
        ).exists():
            raise forms.ValidationError(
                'This email address is already registered.'
            )

        return email
