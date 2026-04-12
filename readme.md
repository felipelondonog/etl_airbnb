# PROCESO ETL CON DATASETS DE AIRBNB

Elaborado por: Felipe Londoño García, Marlon García Sepúlveda y Andrés Felipe Villa Calderón - Grupo 190304015-1

Responsabilidades:

Andrés Felipe Villa Calderón: 

## Punto 2: Análisis Exploratorio de Datos (EDA) completo en Jupyter Notebook, incluyendo generación de gráficas, identificación de valores nulos, outliers, correlaciones y documentación de hallazgos.  

## Punto 3: Implementación de la clase `Transformacion` con limpieza de datos, normalización de fechas, desanidado de `amenities`, tratamiento de outliers en `minimum_nights`, manejo de columnas vacías (price), y registro de logs.  
## - Integración de la transformación en el flujo principal (`main.py`).


Este proyecto implementa un flujo ETL para datos de Airbnb de Ciudad Autónoma de Buenos Aires:
1. Extracción desde MongoDB.
2. Transformación de cada colección.
3. Carga en SQLite y exportación a XLSX.

## Parámetros del proyecto

- Base de datos MongoDB: AirbnbBuenosAires
- URI por defecto: mongodb://localhost:27017/
- Colecciones esperadas: Listings, Reviews, Calendar

## Prerrequisitos

- Python 3.10 o superior.
- MongoDB local activo con la base AirbnbBuenosAires.
- Entorno virtual recomendado para ejecutar el flujo.
- sqlite3 no requiere instalación adicional porque hace parte de la librería estándar de Python.

## Instalación

1. Crear entorno virtual:

	python -m venv venv

2. Activar entorno virtual:

	- PowerShell: venv\Scripts\Activate.ps1
	- CMD: venv\Scripts\activate.bat

3. Instalar dependencias:

	pip install -r requirements.txt

## Ejecución

Ejecutar el flujo completo ETL:

python src/main.py --db AirbnbBuenosAires

También puede ajustar URI y base:

python src/main.py --uri mongodb://localhost:27017/ --db AirbnbBuenosAires

## Salidas esperadas

Al finalizar una corrida exitosa se generan:

- Carpeta logs con archivo tipo logs/log_YYYYMMDD_HHMM.txt.
- Archivo SQLite en output/airbnb.db con tablas:
  - listings_clean
  - reviews_clean
  - calendar_clean
- Archivos Excel en output:
  - listings_clean.xlsx
  - reviews_clean.xlsx
  - calendar_clean.xlsx
