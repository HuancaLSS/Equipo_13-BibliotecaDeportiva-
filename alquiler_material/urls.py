from django.urls import path
from . import views

urlpatterns = [
    # --- VISTAS PÚBLICAS Y AUTENTICACIÓN ---
    path('', views.inicio, name='inicio'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('registro/', views.registro, name='registro'),

    # --- ZONA USUARIOS (SOCIOS) ---
    path('materiales/', views.lista_materiales, name='lista_materiales'),
    path('solicitar/<int:material_id>/', views.solicitar_material, name='solicitar_material'),
    path('mis-alquileres/', views.mis_alquileres, name='mis_alquileres'),
    path('devolver/<int:alquiler_id>/', views.devolver_material, name='devolver_material'),

    # --- ZONA ADMINISTRADOR (SUPERUSUARIO) ---
    # CAMBIO IMPORTANTE: Cambiamos 'admin/' por 'gestion/' para evitar choques
    
    path('dashboard/', views.dashboard, name='dashboard'),

    # Gestión de Socios
    path('gestion/socios/', views.lista_socios, name='lista_socios'),
    path('gestion/socios/crear/', views.crear_socio, name='crear_socio'),
    path('gestion/socios/editar/<int:pk>/', views.editar_socio, name='editar_socio'),
    path('gestion/socios/eliminar/<int:pk>/', views.eliminar_socio, name='eliminar_socio'),

    # Gestión de Materiales
    path('gestion/materiales/', views.lista_materiales_admin, name='lista_materiales_admin'),
    path('gestion/materiales/crear/', views.crear_material, name='crear_material'),
    path('gestion/materiales/editar/<int:pk>/', views.editar_material, name='editar_material'),
    path('gestion/materiales/eliminar/<int:pk>/', views.eliminar_material, name='eliminar_material'),

    # Gestión de Condiciones
    path('gestion/condiciones/', views.lista_condiciones, name='lista_condiciones'),
    path('gestion/condiciones/crear/', views.crear_condicion, name='crear_condicion'),
    path('gestion/condiciones/editar/<int:pk>/', views.editar_condicion, name='editar_condicion'),
    path('gestion/condiciones/eliminar/<int:pk>/', views.eliminar_condicion, name='eliminar_condicion'),

    # Gestión de Alquileres
    path('gestion/alquileres/', views.lista_alquileres, name='lista_alquileres'),
    path('gestion/alquileres/editar/<int:alquiler_id>/', views.editar_alquiler, name='editar_alquiler'),
    path('gestion/alquileres/eliminar/<int:pk>/', views.eliminar_alquiler, name='eliminar_alquiler'),
]