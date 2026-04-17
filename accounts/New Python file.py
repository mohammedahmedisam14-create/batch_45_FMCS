from django import forms
from .models import Student

class EmailForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['email']
        widgets = {
            'email': forms.EmailInput(attrs={'placeholder': 'أدخل بريدك الإلكتروني'})
        }