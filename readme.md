# PROCESO ETL CON DATASETS DE AIRBNB

Elaborado por - Responsabilidades:
- Felipe Londoño García: Fase de extracción, conexión de la base de datos y configuración del logger.
- Marlon García Sepúlveda: Fase de carga a SQLite y exporte a archivos .xlsx, gestión de logs.
- Andrés Felipe Villa Calderón: Fase de transformación y Ánalisis Exploratorio de Datos, gestión de logs.
Grupo 190304015-1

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