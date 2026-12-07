from django import forms
from django.contrib.auth import get_user_model

User = get_user_model()


class CreationCompteAdminForm(forms.ModelForm):
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput,
        min_length=8,
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "role", "password"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].required = True
        self.fields["role"].choices = [
            ("", "--- Choisir un rôle ---"),
            *User.Role.choices,
        ]

    def clean_role(self):
        role = self.cleaned_data.get("role")
        valid_roles = dict(User.Role.choices).keys()
        if not role or role not in valid_roles:
            raise forms.ValidationError("Un rôle valide est obligatoire pour créer un compte.")
        return role

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class ModificationRoleForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["role", "is_active"]

    def clean_role(self):
        role = self.cleaned_data.get("role")
        if role not in dict(User.Role.choices).keys():
            raise forms.ValidationError("Rôle invalide.")
        return role