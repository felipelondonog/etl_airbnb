from __future__ import annotations

import argparse

from conexion_mongodb import ConexionMongoDB
from extraccion import Extraccion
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

if __name__ == "__main__":
    main()
