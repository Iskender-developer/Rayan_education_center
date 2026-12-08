from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

from .models import Group
User = get_user_model()


class StudentCreationForm(UserCreationForm):

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
        )

    def save(self, commit=True):
        user = super().save(commit=False)

        user.role = "STUDENT"

        if commit:
            user.save()

        return user

class StudentEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = (
            'username',
            'first_name',
            'last_name',
            'email',
            'phone'
        )

class GroupAssignmentForm(forms.Form):
    group = forms.ModelChoiceField(
        queryset=Group.objects.all(),
        empty_label="Select a group"
    )

class GroupCreationForm(forms.ModelForm):

    class Meta:
        model = Group
        fields = ["name"]