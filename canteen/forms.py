from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile, Order, Location


class RegistrationForm(UserCreationForm):
    """Student registration form."""
    first_name = forms.CharField(max_length=50, required=True)
    last_name = forms.CharField(max_length=50, required=True)
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=20, required=False, label='Phone Number')

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'phone_number',
                  'password1', 'password2']

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '')
        if not phone:
            return phone
        digits_only = ''.join(filter(str.isdigit, phone))
        if len(phone.replace('+', '').replace(' ', '').replace('-', '')) != len(digits_only):
            raise forms.ValidationError("Phone number must contain digits only (spaces, dashes, and '+' are allowed).")
        if len(digits_only) > 10:
            raise forms.ValidationError("Phone number must be at most 10 digits.")
        return phone

    def clean_email(self):
        email = self.cleaned_data.get('email', '')
        if '@' not in email:
            raise forms.ValidationError("Please enter a valid email address containing '@'.")
        local, _, domain = email.partition('@')
        if not local:
            raise forms.ValidationError("Please enter a valid email address.")
        if '.' not in domain:
            raise forms.ValidationError("Email must have a valid domain (e.g. @gmail.com).")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            UserProfile.objects.create(
                user=user,
                phone_number=self.cleaned_data.get('phone_number', ''),
                role='student'
            )
        return user


class UserProfileForm(forms.ModelForm):
    """Form to edit basic user info."""
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=50)
    email = forms.EmailField()

    class Meta:
        model = UserProfile
        fields = ['phone_number']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['email'].initial = user.email


class OrderForm(forms.Form):
    """Form to place an order at a specific location."""
    small_box_qty = forms.IntegerField(min_value=0, max_value=2, initial=0)
    medium_box_qty = forms.IntegerField(min_value=0, max_value=2, initial=0)
    large_box_qty = forms.IntegerField(min_value=0, max_value=2, initial=0)

    def clean(self):
        cleaned_data = super().clean()
        total = (cleaned_data.get('small_box_qty', 0) +
                 cleaned_data.get('medium_box_qty', 0) +
                 cleaned_data.get('large_box_qty', 0))
        if total == 0:
            raise forms.ValidationError("Please select at least one box.")
        if total > 2:
            raise forms.ValidationError("You can order at most 2 boxes at a time.")
        return cleaned_data


class LocationStockForm(forms.ModelForm):
    """Admin form to update stock at a location."""
    class Meta:
        model = Location
        fields = ['small_box_stock', 'medium_box_stock', 'large_box_stock']
        labels = {
            'small_box_stock': 'Small Box Stock',
            'medium_box_stock': 'Medium Box Stock',
            'large_box_stock': 'Large Box Stock',
        }
