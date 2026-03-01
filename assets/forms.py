from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User

class CustomCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'email', 'role')

from .models import MaintenanceLog

class MaintenanceLogForm(forms.ModelForm):
    service_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label='Service Date'
    )

    class Meta:
        model = MaintenanceLog
        fields = ['service_date', 'description', 'cost']
