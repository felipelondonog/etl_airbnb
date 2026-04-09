# PROCESO DE ETL CON DATASETS DE AIRBNB

Elaborado por: Felipe Londoño García, Marlon García Sepúlveda y Andrés Felipe Villa Calderón - Grupo 190304015-1

El presente proyecto tiene como objetivo aplicar los conceptos de un proceso ETL sobre unos datasets de Airbnb de Ciudad Autónoma de Buenos Aires. Los datasets deben estar alojados en una base datos de MongoDB para que sen extraidos, transformados y cargados mediante un flujo automatizado de Python.
Por favor leer el presente archivo para una correcta ejecución del proyecto.

## Parámetros
Nombre de la base de datos: AirbnbBuenosAires
URI de conexión: mongodb://localhost:27017/
Nombre de las colecciones: Listings, Reviews, Calendar

## Fase de Extracción

Antes de ejecutar la clase de extracción, asegúrese de crear un entorno virtual y de tener instaladas las siguientes librerías:
Inicialización del entorno virtual: `python -m venv venv`. Después ejecute en CMD: `venv\Scripts\activate.bat`
Librería pandas: `pip install pandas`
Librería pymongo: `pip install pandas pymongo`

Para ejecutar la clase main.py que ejecuta la clase de extracción, ejecutar en la terminal de comandos:
`python src/main.py --db AirbnbBuenosAires`

Una vez se realiza la extracción, se creará una carpeta "logs" (en caso de que no esté creada inicialmente), donde se almacenará el detalle de las operaciones realizadas por el script.