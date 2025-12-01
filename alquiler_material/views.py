from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import F, Q
from django.db import transaction # Importante para integridad de datos
from django.utils import timezone
from django.contrib import messages 
from datetime import timedelta

# Importamos los modelos y formularios
from .models import Material, Alquiler, Socio, Condicion
from .forms import SocioForm, MaterialForm, EditarAlquilerForm, CondicionForm

# -------------------- DECORADOR CUSTOM --------------------
# Verifica si el usuario es superusuario. Si no, lo manda a la lista normal.
def superuser_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_superuser:
            messages.error(request, "Acceso denegado: No tienes permisos de administrador.")
            return redirect('lista_materiales')
        return view_func(request, *args, **kwargs)
    return wrapper

# -------------------- VISTAS GENERALES --------------------

def inicio(request):
    return render(request, 'comun/inicio.html')

def login_view(request):
    # Maneja el inicio de sesión manual.
    if request.user.is_authenticated:
        # Si ya está logueado, redirigir según su rol
        if request.user.is_superuser:
            return redirect('dashboard')
        return redirect('lista_materiales')

    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        
        if user:
            login(request, user)
            # Redirección inteligente según rol
            if user.is_superuser:
                return redirect('dashboard')
            return redirect('lista_materiales')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos')
            
    return render(request, 'comun/login.html')

def logout_view(request):
    # Cierra la sesión y redirige al inicio
    logout(request)
    messages.info(request, "Has cerrado sesión correctamente.")
    return redirect('inicio')

def registro(request):
    # Registra un nuevo usuario y su perfil de Socio.
    # Usa transaction.atomic para asegurar que se creen AMBOS o NINGUNO.
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Validación rápida de existencia
        if User.objects.filter(username=username).exists():
            messages.error(request, 'El nombre de usuario ya está en uso.')
            return render(request, 'comun/registro.html')

        form_socio = SocioForm(request.POST) 
        
        if form_socio.is_valid() and username and password:
            try:
                with transaction.atomic(): # Inicia bloque seguro
                    # 1. Crear Usuario
                    user = User.objects.create_user(username=username, password=password)
                    
                    # 2. Crear Socio vinculado
                    socio = form_socio.save(commit=False)
                    socio.user = user 
                    socio.save()

                # Si todo sale bien, logueamos y redirigimos
                login(request, user)
                messages.success(request, '¡Bienvenido al equipo! Tu cuenta ha sido creada.')
                return redirect('lista_materiales')
                
            except Exception as e:
                messages.error(request, f"Hubo un error al crear la cuenta: {e}")
        else:
            messages.error(request, 'Por favor verifica los datos del formulario.')
    else:
        form_socio = SocioForm()

    return render(request, 'comun/registro.html', {'form': form_socio})

# -------------------- VISTAS ALQUILER (Usuarios) --------------------

@login_required
def lista_materiales(request):
    # Muestra todos los materiales disponibles para préstamo.
    # Filtramos solo los que tienen stock para no llenar la vista de cosas agotadas
    materiales = Material.objects.filter(cantidad__gt=0) 
    
    # Obtenemos el socio actual de forma segura
    socio = None
    if not request.user.is_superuser:
        socio = get_object_or_404(Socio, user=request.user)
        
    return render(request, 'socio/lista_materiales.html', {'materiales': materiales, 'socio': socio})

@login_required
@transaction.atomic
def solicitar_material(request, material_id):
    # Procesa la solicitud de préstamo de un material.
    socio = get_object_or_404(Socio, user=request.user)
    # Bloqueamos el registro para evitar conflictos de stock simultáneos
    material = Material.objects.select_for_update().get(id=material_id)

    if material.cantidad > 0:
        # Creamos el alquiler
        Alquiler.objects.create(
            socio=socio,
            material=material,
            fecha_prestamo=timezone.now(),
            estado=Alquiler.EstadoAlquiler.PRESTADO,
            multa=0
        )
        
        # Restamos stock
        material.cantidad = F('cantidad') - 1
        material.save()
        
        # Mensaje de éxito 
        messages.success(request, f'¡Éxito! Has alquilado: {material.nombre}. Recuerda devolverlo en 7 días.')
    else:
        messages.error(request, 'Lo sentimos, este material se acaba de agotar.')

    return redirect('mis_alquileres')

@login_required
def mis_alquileres(request):

    actualizar_mora_automatica()
    
    # Historial de préstamos del socio logueado
    socio = get_object_or_404(Socio, user=request.user)
    # select_related optimiza la consulta SQL (trae datos del material en 1 sola query)
    alquileres = Alquiler.objects.filter(socio=socio).select_related('material').order_by('-fecha_prestamo')
    return render(request, 'socio/mis_alquileres.html', {'alquileres': alquileres, 'socio': socio})

@login_required
def devolver_material(request, alquiler_id):
    # Procesa la devolución y el cálculo de multas.
    socio = get_object_or_404(Socio, user=request.user)
    alquiler = get_object_or_404(Alquiler, id=alquiler_id, socio=socio)
    
    if alquiler.estado == Alquiler.EstadoAlquiler.DEVUELTO:
        messages.info(request, "Este material ya fue devuelto anteriormente.")
        return redirect('mis_alquileres')

    condiciones = Condicion.objects.all()

    if request.method == 'POST':
        # Obtenemos condición del formulario
        estado_fisico_id = request.POST.get('condicion')
        condicion_fisica = get_object_or_404(Condicion, id=estado_fisico_id)
        
        # Actualizamos datos del alquiler
        alquiler.condicion = condicion_fisica
        alquiler.estado = Alquiler.EstadoAlquiler.DEVUELTO
        alquiler.fecha_devolucion = timezone.now()

        # LÓGICA DE MULTA
        # Aquí definimos el límite de días sin multa
        dias_permitidos = 7 
        
        tiempo_transcurrido = alquiler.fecha_devolucion - alquiler.fecha_prestamo
        dias_reales = tiempo_transcurrido.days

        if dias_reales > dias_permitidos:
            dias_extra = dias_reales - dias_permitidos
            alquiler.multa = dias_extra * 5.0  # $5 por día de retraso
        else:
            alquiler.multa = 0
        
        alquiler.save()

        # Devolvemos el stock
        # Usamos update para ser más eficientes
        Material.objects.filter(id=alquiler.material.id).update(cantidad=F('cantidad') + 1)

        messages.success(request, f'Material devuelto. Estado: {condicion_fisica.nombre}')
        if alquiler.multa > 0:
            messages.warning(request, f'Se aplicó una multa de ${alquiler.multa} por demora.')
            
        return redirect('mis_alquileres')

    return render(request, 'socio/devolver_material.html', {'alquiler': alquiler, 'condiciones': condiciones})

# -------------------- CRUD SUPERUSUARIO (DASHBOARD) --------------------
@superuser_required
def dashboard(request):
    actualizar_mora_automatica()

    # Totales Simples
    total_socios = Socio.objects.count()
    total_materiales = Material.objects.count()
    
    # Préstamos Activos
    alquileres_activos = Alquiler.objects.filter(fecha_devolucion__isnull=True).count()
    
    # Cálculo de demoras
    # Filtramos los que están en estado 'Mora' y no han sido devueltos
    en_mora = Alquiler.objects.filter(
        estado='Mora', 
        fecha_devolucion__isnull=True
    ).count()

    context = {
        'total_socios': total_socios,
        'total_materiales': total_materiales,
        'alquileres_activos': alquileres_activos,
        'en_mora': en_mora
    }
    return render(request, 'administracion/dashboard.html', context)

# --- Gestión de Socios ---
@superuser_required
def lista_socios(request):
    socios = Socio.objects.select_related('user').all()
    return render(request, 'administracion/lista_socios.html', {'socios': socios})

@superuser_required
def crear_socio(request):
    if request.method == 'POST':
        form = SocioForm(request.POST)
        # Recogemos datos manuales de auth
        username = request.POST.get('username_manual')
        password = request.POST.get('password_manual')
        
        if form.is_valid() and username and password:
            try:
                with transaction.atomic():
                    user = User.objects.create_user(username=username, password=password)
                    socio = form.save(commit=False)
                    socio.user = user
                    socio.save()
                messages.success(request, "Socio registrado correctamente.")
                return redirect('lista_socios')
            except Exception as e:
                messages.error(request, f"Error al crear socio: {e}")
    else:
        form = SocioForm()
    
    return render(request, 'administracion/form_socio.html', {'form': form, 'es_creacion': True})

@superuser_required
def editar_socio(request, pk):
    socio = get_object_or_404(Socio, pk=pk)
    if request.method == 'POST':
        form = SocioForm(request.POST, instance=socio)
        if form.is_valid():
            form.save()
            messages.success(request, "Datos del socio actualizados.")
            return redirect('lista_socios')
    else:
        form = SocioForm(instance=socio)
    return render(request, 'administracion/form_socio.html', {'form': form, 'socio': socio, 'es_creacion': False})

@superuser_required
def eliminar_socio(request, pk):
    socio = get_object_or_404(Socio, pk=pk)
    if request.method == 'POST':
        user = socio.user
        try:
            with transaction.atomic():
                socio.delete()
                user.delete() # Elimina también la cuenta de usuario vinculada
            messages.success(request, "Socio y cuenta de usuario eliminados.")
            return redirect('lista_socios')
        except Exception as e:
            messages.error(request, "Error al eliminar.")
    return render(request, 'administracion/confirmar_eliminar.html', {'obj': socio})

# --- Gestión de Materiales ---
@superuser_required
def lista_materiales_admin(request):
    orden = request.GET.get('orden', '')
    materiales = Material.objects.all()
    
    if orden == 'stock_asc':
        materiales = materiales.order_by('cantidad')
    elif orden == 'stock_desc':
        materiales = materiales.order_by('-cantidad')
    elif orden == 'nombre_asc':
        materiales = materiales.order_by('id')
    elif orden == 'nombre_desc':
        materiales = materiales.order_by('-id')
        
    return render(request, 'administracion/lista_materiales_admin.html', {'materiales': materiales})

@superuser_required
def crear_material(request):
    if request.method == 'POST':
        form = MaterialForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Material añadido al inventario.")
            return redirect('lista_materiales_admin')
    else:
        form = MaterialForm()
    return render(request, 'administracion/form_material.html', {'form': form})

@superuser_required
def editar_material(request, pk):
    material = get_object_or_404(Material, pk=pk)
    if request.method == 'POST':
        form = MaterialForm(request.POST, instance=material)
        if form.is_valid():
            form.save()
            messages.success(request, "Material actualizado.")
            return redirect('lista_materiales_admin')
    else:
        form = MaterialForm(instance=material)
    return render(request, 'administracion/form_material.html', {'form': form, 'material': material})

@superuser_required
def eliminar_material(request, pk):
    material = get_object_or_404(Material, pk=pk)
    if request.method == 'POST':
        material.delete()
        messages.success(request, "Material eliminado del inventario.")
        return redirect('lista_materiales_admin')
    return render(request, 'administracion/confirmar_eliminar.html', {'obj': material})

# --- Gestión de Alquileres (Admin) ---

@superuser_required
def lista_alquileres(request):
    # Actualización automática
    actualizar_mora_automatica()

    # Obtener parámetro (Por defecto 'prestamo' si no hay nada)
    orden = request.GET.get('orden', 'prestamo')
    
    # Consulta base
    alquileres = Alquiler.objects.select_related('socio', 'material').all()

    # Lógica de ordenamiento según parámetro
    if orden == 'prestamo':
        # Muestra los Préstamos más recientes primero
        alquileres = alquileres.order_by('-fecha_prestamo')
        
    elif orden == 'devolucion':
        # Muestra primero los que tienen fecha de devolución más cercana (o vencida)
        alquileres = alquileres.order_by('-fecha_devolucion')
        
    elif orden == 'estado_asc':
        # Orden alfabético por estado (A-Z) + Fecha reciente
        alquileres = alquileres.order_by('estado', '-fecha_prestamo')
        
    elif orden == 'estado_desc':
        # Orden alfabético inverso por estado (Z-A) + Fecha reciente
        alquileres = alquileres.order_by('-estado', '-fecha_prestamo')
        
    else:
        # Fallback de seguridad
        alquileres = alquileres.order_by('-fecha_prestamo')

    return render(request, 'administracion/lista_alquileres.html', {'alquileres': alquileres})

@superuser_required
def editar_alquiler(request, alquiler_id):
    alquiler = get_object_or_404(Alquiler, id=alquiler_id)
    
    if request.method == "POST":
        form = EditarAlquilerForm(request.POST, instance=alquiler)
        if form.is_valid():
            form.save()
            messages.success(request, "Registro de alquiler modificado.")
            return redirect("lista_alquileres")
    else:
        form = EditarAlquilerForm(instance=alquiler)

    return render(request, "administracion/editar_alquiler.html", {
        "form": form,
        "alquiler": alquiler
    })

@superuser_required
def eliminar_alquiler(request, pk):
    alquiler = get_object_or_404(Alquiler, pk=pk)
    if request.method == 'POST':
        alquiler.delete()
        messages.success(request, "Registro de alquiler eliminado.")
        return redirect('lista_alquileres')
    return render(request, 'administracion/confirmar_eliminar.html', {'obj': alquiler})

def actualizar_mora_automatica():
    # Busca alquileres que siguen en estado 'Prestado' pero ya pasaron su fecha límite (7 días).
    # Actualiza su estado a 'Mora' en la base de datos permanentemente.
    
    # Definimos el límite (Hoy hace 7 días)
    fecha_limite = timezone.now() - timedelta(days=7)
    
    # Filtramos: Estado es Prestado Y Fecha es vieja Y No se ha devuelto
    alquileres_vencidos = Alquiler.objects.filter(
        estado=Alquiler.EstadoAlquiler.PRESTADO,
        fecha_prestamo__lt=fecha_limite,
        fecha_devolucion__isnull=True
    )
    
    # Actualizamos masivamente (Es muy rápido y eficiente)
    if alquileres_vencidos.exists():
        alquileres_vencidos.update(estado=Alquiler.EstadoAlquiler.MORA)

# --- Gestión de Condiciones ---
@superuser_required
def lista_condiciones(request):
    condiciones = Condicion.objects.all()
    return render(request, 'administracion/lista_condiciones.html', {'condiciones': condiciones})

@superuser_required
def crear_condicion(request):
    if request.method == 'POST':
        form = CondicionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Nueva condición creada.")
            return redirect('lista_condiciones')
    else:
        form = CondicionForm()
    return render(request, 'administracion/form_condicion.html', {'form': form})

@superuser_required
def editar_condicion(request, pk):
    condicion = get_object_or_404(Condicion, pk=pk)
    if request.method == 'POST':
        form = CondicionForm(request.POST, instance=condicion)
        if form.is_valid():
            form.save()
            messages.success(request, "Condición actualizada.")
            return redirect('lista_condiciones')
    else:
        form = CondicionForm(instance=condicion)
    return render(request, 'administracion/form_condicion.html', {'form': form, 'condicion': condicion})

@superuser_required
def eliminar_condicion(request, pk):
    condicion = get_object_or_404(Condicion, pk=pk)
    if request.method == 'POST':
        condicion.delete()
        messages.success(request, "Condición eliminada.")
        return redirect('lista_condiciones')
    return render(request, 'administracion/confirmar_eliminar.html', {'obj': condicion})