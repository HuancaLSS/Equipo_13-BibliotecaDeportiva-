from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator # Importante para evitar números negativos
from decimal import Decimal

class Condicion(models.Model):
    """
    Modelo que representa el estado físico de un material (ej. Nuevo, Bueno, Dañado).
    Actúa como un catálogo para normalizar los estados en la base de datos.
    """
    nombre = models.CharField(
        max_length=50, 
        verbose_name="Nombre de la condición"
    )

    class Meta:
        verbose_name = "Condición"
        verbose_name_plural = "Condiciones"
        ordering = ['nombre'] # Ordena alfabéticamente por defecto en el admin

    def __str__(self):
        return self.nombre


class Socio(models.Model):
    # Extensión del usuario del sistema para incluir datos específicos de la membresía.
    # Vincula la cuenta de autenticación (User) con datos personales.
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        verbose_name="Usuario de sistema"
    )
    nombre = models.CharField(
        max_length=100, 
        verbose_name="Nombre Completo"
    )
    # Nota: unique=True ya crea implícitamente un índice en la mayoría de DBs, 
    # pero db_index=True refuerza la optimización de búsqueda.
    ci = models.CharField(
        max_length=20, 
        unique=True, 
        db_index=True, 
        verbose_name="Cédula de Identidad"
    )
    telefono = models.CharField(
        max_length=20, 
        blank=True, 
        verbose_name="Teléfono"
    )
    direccion = models.CharField(
        max_length=200, 
        blank=True, 
        verbose_name="Dirección Domiciliaria"
    )

    class Meta:
        verbose_name = "Socio"
        verbose_name_plural = "Socios"

    def __str__(self):
        return f"{self.nombre} (CI: {self.ci})"


class Material(models.Model):
    # Representa el inventario de artículos deportivos disponibles para préstamo.
    # Almacena la información descriptiva y la cantidad disponible en stock.
    nombre = models.CharField(
        max_length=100, 
        verbose_name="Nombre del Material"
    )
    descripcion = models.TextField(
        blank=True, 
        verbose_name="Descripción detallada"
    )
    condicion = models.ForeignKey(
        Condicion, 
        on_delete=models.SET_NULL, 
        null=True, 
        verbose_name="Estado actual"
    )
    # Se añade validador para que el stock nunca sea menor a 0
    cantidad = models.IntegerField(
        default=1, 
        validators=[MinValueValidator(0)],
        verbose_name="Stock disponible"
    )

    # Se mantiene CharField para la ruta string del archivo de imagen
    imagen = models.CharField(
        max_length=255, 
        default='sin_imagen.png', 
        verbose_name="Nombre de archivo de imagen",
        help_text="Escribe solo el nombre del archivo (ej: balon.png). La ruta base es static/img/materiales/"
    )

    class Meta:
        verbose_name = "Material"
        verbose_name_plural = "Materiales"

    def __str__(self):
        return f"{self.nombre} ({self.cantidad} disp.)"


class Alquiler(models.Model):
    # Registro transaccional de los préstamos realizados.
    # Controla quién tiene qué material, cuándo lo sacó y en qué estado se devolvió.
    
    class EstadoAlquiler(models.TextChoices):
        PRESTADO = 'Prestado', 'Prestado (En curso)'
        DEVUELTO = 'Devuelto', 'Devuelto (Finalizado)'
        MORA = 'Demora', 'En Mora (Atrasado)'

    socio = models.ForeignKey(
        Socio, 
        on_delete=models.CASCADE, 
        related_name='alquileres',
        verbose_name="Socio solicitante"
    )
    material = models.ForeignKey(
        Material, 
        on_delete=models.CASCADE, 
        related_name='alquileres',
        verbose_name="Material prestado"
    )
    
    fecha_prestamo = models.DateTimeField(
        default=timezone.now,
        verbose_name="Fecha de préstamo"
    )
    fecha_devolucion = models.DateTimeField(
        null=True, 
        blank=True,
        verbose_name="Fecha real de devolución"
    )
    
    estado = models.CharField(
        max_length=50, 
        choices=EstadoAlquiler.choices, 
        default=EstadoAlquiler.PRESTADO,
        verbose_name="Estado del préstamo"
    )
    
    # DecimalField es más preciso para dinero que FloatField
    multa = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Multa aplicada ($)"
    )
    
    # Condición en la que se devuelve el objeto
    condicion = models.ForeignKey(
        Condicion, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="Condición al devolver"
    )

    class Meta:
        verbose_name = "Alquiler"
        verbose_name_plural = "Alquileres"
        ordering = ['-fecha_prestamo'] # Muestra los préstamos más recientes primero

    def __str__(self):
        # Muestra un resumen claro: Quién - Qué - Estado
        return f"Alquiler #{self.id}: {self.socio.nombre} - {self.material.nombre} ({self.get_estado_display()})"