# 3. Instalación, estructura de archivos, código fuente, BD

## 3.1. Instalación
Para el despliegue del sistema en un entorno local de desarrollo, se deben seguir los siguientes pasos en la terminal, asegurando previamente la instalación de Python y el gestor de base de datos MySQL:

1.  **Clonación del repositorio:**
    Descargar el código fuente del proyecto desde el repositorio de control de versiones.
    
2.  **Configuración del entorno virtual:**
    Se recomienda aislar las dependencias del proyecto:
    `python -m venv venv`
    `venv\Scripts\activate`

3.  **Instalación de dependencias:**
    Ejecutar el comando para instalar las librerías necesarias (Django, Pillow, mysqlclient, etc.):
    `pip install -r requirements.txt`

4.  **Configuración de Base de Datos y Migraciones:**
    Una vez creada la base de datos en MySQL, se ejecutan las migraciones para generar las tablas:
    `python manage.py migrate`

5.  **Ejecución del servidor:**
    `python manage.py runserver`

## 3.2. Estructura de Archivos
El proyecto sigue el patrón de diseño MVT (Modelo-Vista-Template) propio del framework Django. La estructura de directorios principal es la siguiente:

* **`manage.py`**: Utilidad de línea de comandos para interactuar con el proyecto.
* **`bd/`**: Carpeta de configuración del proyecto (settings, urls principales).
* **`alquiler_material/`**: Aplicación principal que contiene la lógica de negocio.
    * `models.py`: Definición de las tablas (Socio, Material, Alquiler).
    * `views.py`: Lógica para procesar las peticiones y respuestas.
    * `urls.py`: Definición de las rutas de acceso.
* **`templates/`**: Archivos HTML que definen la interfaz de usuario.
* **`static/`**: Archivos estáticos (CSS, JavaScript, imágenes del diseño).
* **`media/`**: Carpeta destinada a las imágenes subidas por los usuarios (fotos de los materiales).

*[INSERTAR AQUÍ CAPTURA DE PANTALLA DE LA ESTRUCTURA DE CARPETAS EN EL EDITOR DE CÓDIGO]*

## 3.3. Código Fuente (Ejemplo del Modelo)
A continuación, se presenta un fragmento clave del archivo `models.py` correspondiente a la tabla `Material`, la cual gestiona el inventario deportivo y sus imágenes:

```python
class Material(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    cantidad = models.IntegerField()
    condicion = models.ForeignKey(Condicion, on_delete=models.CASCADE)
    imagen = models.ImageField(upload_to='materiales/')

    def __str__(self):
        return self.nombre
