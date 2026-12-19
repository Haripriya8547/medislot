
from django import forms
from .models import Prescription


class PrescriptionForm(forms.ModelForm):

    class Meta:
        model = Prescription
        fields = [
            'diagnosis',
            'medicines',
            'instructions'
        ]

        widgets = {
            'diagnosis': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Enter patient diagnosis'
            }),

            'medicines': forms.Textarea(attrs={
                'rows': 5,
                'placeholder': 'Enter medicine name, dosage and duration'
            }),

            'instructions': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Enter additional instructions'
            }),
        }

