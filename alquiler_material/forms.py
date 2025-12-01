from django import forms
from .models import Socio, Material, Alquiler, Condicion

# Clases de estilo Tailwind unificadas para todos los inputs
INPUT_CLASSES = 'w-full px-4 py-3 rounded-xl border border-slate-300 bg-white focus:bg-white focus:border-blue-500 focus:ring-4 focus:ring-blue-100 outline-none transition text-slate-700 shadow-sm placeholder-slate-400'
SELECT_CLASSES = 'w-full px-4 py-3 rounded-xl border border-slate-300 bg-white text-slate-700 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 outline-none transition shadow-sm cursor-pointer appearance-none'
CHECKBOX_CLASSES = 'w-5 h-5 text-blue-600 bg-gray-100 border-gray-300 rounded focus:ring-blue-500 focus:ring-2'

class SocioForm(forms.ModelForm):
    class Meta:
        model = Socio
        fields = ['nombre', 'ci', 'telefono', 'direccion']     
        widgets = {
            'nombre': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Nombre Completo'}),
            'ci': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Cédula de Identidad'}),
            'telefono': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Teléfono (Opcional)'}),
            'direccion': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Dirección (Opcional)'}),
        }

class MaterialForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = ['nombre', 'descripcion', 'cantidad', 'condicion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Ej. Balón de Fútbol'}),
            'descripcion': forms.Textarea(attrs={'class': INPUT_CLASSES, 'rows': 3, 'placeholder': 'Detalles del material...'}),
            'cantidad': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'placeholder': '0'}),
            'condicion': forms.Select(attrs={'class': SELECT_CLASSES}),
        }

class AlquilerForm(forms.ModelForm):
    class Meta:
        model = Alquiler
        fields = ['socio', 'material', 'fecha_prestamo']
        widgets = {
            'socio': forms.Select(attrs={'class': SELECT_CLASSES}),
            'material': forms.Select(attrs={'class': SELECT_CLASSES}),
            'fecha_prestamo': forms.DateInput(attrs={'class': INPUT_CLASSES, 'type': 'date'}),
        }

class EditarAlquilerForm(forms.ModelForm):
    class Meta:
        model = Alquiler
        fields = ['socio', 'material', 'condicion', 'estado', 'multa', 'fecha_devolucion']
        widgets = {
            'socio': forms.Select(attrs={'class': SELECT_CLASSES}),
            'material': forms.Select(attrs={'class': SELECT_CLASSES}),
            'condicion': forms.Select(attrs={'class': SELECT_CLASSES}),
            'estado': forms.Select(attrs={'class': SELECT_CLASSES}),
            'multa': forms.NumberInput(attrs={'class': INPUT_CLASSES, 'step': '0.5'}),
            'fecha_devolucion': forms.DateInput(attrs={'class': INPUT_CLASSES, 'type': 'date'}),
        }

class CondicionForm(forms.ModelForm):
    class Meta:
        model = Condicion
        fields = ['nombre']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': INPUT_CLASSES, 'placeholder': 'Ej. Nuevo, Usado, Dañado'}),
        }