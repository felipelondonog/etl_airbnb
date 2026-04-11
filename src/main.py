from __future__ import annotations

import argparse

from conexion_mongodb import ConexionMongoDB
from extraccion import Extraccion
from transformacion import Transformacion
from logger_config import configurar_logger

# Ejecuta el proceso de extraccion, configura el logger y establece la conexion a MongoDB
def main() -> None:
    # Congifuración de la URI de MongoDB y el nombre de la BD
    parser = argparse.ArgumentParser(
        description="Extrae colecciones de Airbnb desde MongoDB a DataFrames."
    )
    parser.add_argument(
        "--uri",
        default="mongodb://localhost:27017/",
        help="URI de conexion a MongoDB",
    )
    parser.add_argument(
        "--db",
        dest="database_name",
        default="AirbnbBuenosAires",
        help="Nombre de la base de datos en MongoDB",
    )
    args = parser.parse_args()

    logger = configurar_logger(nombre_logger="extraccion_airbnb", logs_dir="logs")
    conexion = ConexionMongoDB(
        uri=args.uri,
        database_name=args.database_name,
        logger=logger,
    )

# El bloque with garantiza que si ocurre un error durante la extraccion la conexion a MongoDB se cierre correctamente
    with Extraccion(conexion=conexion, logger=logger) as extractor:
        dataframes = extractor.extraer_todo()

# Se imprime en la consola el resumen de las operaciones
        for collection_name, dataframe in dataframes.items():
         print(
            f"{collection_name}: {len(dataframe)} registros, "
            f"{len(dataframe.columns)} columnas"
        )
    
     # --- Inicio de la transformación ---
        # Obtener los DataFrames individuales del diccionario
    listings_df = dataframes.get("Listings")
    calendar_df = dataframes.get("Calendar")
    reviews_df = dataframes.get("Reviews")
        
        # Transformar datos usando la clase Transformacion
    transformer = Transformacion(logger)
    listings_clean, calendar_clean, reviews_clean = transformer.ejecutar_transformacion(
    listings_df, calendar_df, reviews_df
        )
        
        # Mostrar resumen de resultados
    logger.info("=== Resultados de la transformación ===")
    logger.info(f"Listings transformado: {listings_clean.shape[0]} filas, {listings_clean.shape[1]} columnas")
    logger.info(f"Calendar transformado: {calendar_clean.shape[0]} filas, {calendar_clean.shape[1]} columnas")
    logger.info(f"Reviews transformado: {reviews_clean.shape[0]} filas, {reviews_clean.shape[1]} columnas")
        
    if "price_category" in listings_clean.columns:
        categorias = listings_clean["price_category"].value_counts().to_dict()
        logger.info(f"Categorías de precio en Listings: {categorias}")
        
        # La carga del punto 4 se haría aquí mismo, antes de que termine el with.
        
    # Al salir del with, la conexión se cierra automáticamente

if __name__ == "__main__":
    main()
