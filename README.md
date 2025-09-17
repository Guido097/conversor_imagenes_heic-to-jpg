# Conversor HEIC -> JPEG

Descripción técnica
- Este repositorio contiene un script Python `conversor.py` que convierte imágenes HEIC a JPEG.
- Diseñado para ejecutarse localmente. Lee archivos desde la carpeta `input/` y escribe JPEG en `output/`.
- Se asume que los archivos HEIC están en formato compatible con las librerías declaradas en `requirements.txt`.

Requisitos
- Python 3.8+ instalado en el sistema.
- Dependencias listadas en `requirements.txt`. Instálalas en un entorno virtual.

Instalación rápida
1. Abrir PowerShell en la raíz del proyecto.
2. Crear y activar un entorno virtual (opcional pero recomendado):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Instalar dependencias:

```powershell
pip install -r requirements.txt
```

Uso
1. Coloca tus archivos `.heic` dentro de la carpeta `input/`.
2. Ejecuta el conversor:

```powershell
python conversor.py
```

3. Los archivos `.jpg` resultantes se escribirán en la carpeta `output/` con nombres equivalentes.

Notas técnicas
- Manejo de dependencias: `requirements.txt` debería incluir paquetes como `pillow` y `pyheif` o `pyheif-wheels` (según la plataforma) para decodificar HEIC. En Windows a veces es necesario instalar paquetes binarios adicionales; si hay problemas, revisar la salida de error y buscar una distribución precompilada para tu versión de Python.
- Rendimiento: para muchos archivos conviene procesar por lotes y evitar recrear el entorno por cada imagen.
- Privacidad: el repositorio `.gitignore` está configurado para excluir `input/` y `output/` y evitar subir imágenes personales al repositorio público.

Debug y errores comunes
- Si aparece un error de importación relacionado con `pyheif` o `libheif`, prueba instalar `pyheif-wheels` o usa WSL donde las bibliotecas nativas estén disponibles.
- Si las imágenes resultantes están rotadas, podrían necesitar leer metadatos EXIF y aplicar la orientación antes de guardar. Puedes abrir un issue o pedir ayuda si quieres que agregue esa funcionalidad.

Contribuciones
- Abre issues o pull requests para mejoras. Sugiero añadir tests y soporte para subcarpetas si quieres ampliar el proyecto.
