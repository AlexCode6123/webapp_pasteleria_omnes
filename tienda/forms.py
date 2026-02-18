from django import forms
from django.contrib.auth.models import User
from .models import PerfilUsuario, Buzon



class RegistroUsuarioForm(forms.ModelForm):
    telefono = forms.CharField(max_length=15, label="Número de Teléfono")
    direccion = forms.CharField(widget=forms.Textarea, label="Dirección")
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput,  # Esto oculta los caracteres ingresados
    )


    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def save(self, commit=True):
        user = super().save(commit=False)  # No guarda inmediatamente el usuario
        user.set_password(self.cleaned_data['password'])  # Encripta la contraseña
        if commit:
            user.save()
            # Crear perfil de usuario con valores predeterminados si no existe
            PerfilUsuario.objects.get_or_create(
                user=user,
                defaults={
                    'telefono': self.cleaned_data['telefono'],
                    'direccion': self.cleaned_data['direccion']
                }
            )
        return user


class CakeForm(forms.Form):
    shape = forms.CharField(label='Forma', max_length=100)
    color = forms.CharField(label='Color', max_length=100)
    decorations = forms.CharField(label='Decoraciones', max_length=200)


class BuzonForm(forms.ModelForm):
    class Meta:
        model = Buzon
        fields = ['nombre', 'email', 'ciudad', 'mensaje']  # Asegúrate de que los campos existan en tu modelo
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre y Apellido',
                'required': True
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Correo Electrónico',
                'required': True
            }),
            'ciudad': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ciudad',
                'required': True
            }),
            'mensaje': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Sugerencia - Reclamo - Comentario',
                'required': True
            }),
        }