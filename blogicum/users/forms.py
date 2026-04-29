from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.contrib.auth import get_user_model
from django import forms

User = get_user_model()

class RegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

class ProfileEditForm(UserChangeForm):
    password = None  # убираем поле смены пароля из этой формы
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')
