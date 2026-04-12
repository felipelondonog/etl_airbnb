from __future__ import annotations

import argparse
from pathlib import Path

from carga import Carga
from conexion_mongodb import ConexionMongoDB
from extraccion import Extraccion
from transformacion import Transformacion
from logger_config import configurar_logger

# Raiz del proyecto: dos niveles arriba de este archivo (src/main.py -> raiz/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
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

    logs_dir = PROJECT_ROOT / "logs"
    output_dir = PROJECT_ROOT / "output"
    db_path = output_dir / "airbnb.db"

    logger = configurar_logger(nombre_logger="extraccion_airbnb", logs_dir=logs_dir)
    conexion = ConexionMongoDB(
        uri=args.uri,
        database_name=args.database_name,
        logger=logger,
    )

    with Extraccion(conexion=conexion, logger=logger) as extractor:
        dataframes = extractor.extraer_todo()

        for collection_name, dataframe in dataframes.items():
            print(
                f"{collection_name}: {len(dataframe)} registros, "
                f"{len(dataframe.columns)} columnas"
            )

        listings_df = dataframes.get("Listings")
        calendar_df = dataframes.get("Calendar")
        reviews_df = dataframes.get("Reviews")

        transformer = Transformacion(logger)
        listings_clean, calendar_clean, reviews_clean = transformer.ejecutar_transformacion(
            listings_df,
            calendar_df,
            reviews_df,
        )

        logger.info("=== Resultados de la transformacion ===")
        logger.info(
            "Listings transformado: %s filas, %s columnas",
            listings_clean.shape[0],
            listings_clean.shape[1],
        )
        logger.info(
            "Calendar transformado: %s filas, %s columnas",
            calendar_clean.shape[0],
            calendar_clean.shape[1],
        )
        logger.info(
            "Reviews transformado: %s filas, %s columnas",
            reviews_clean.shape[0],
            reviews_clean.shape[1],
        )

        if "price_category" in listings_clean.columns:
            categorias = listings_clean["price_category"].value_counts().to_dict()
            logger.info("Categorias de precio en Listings: %s", categorias)

        logger.info("=== Inicio de etapa de carga ===")
        cargador = Carga(
            df_listings=listings_clean,
            df_reviews=reviews_clean,
            df_calendar=calendar_clean,
            logger=logger,
            db_path=str(db_path),
            output_dir=str(output_dir),
        )
        cargador.ejecutar_carga_completa()
        logger.info("=== Fin de etapa de carga ===")

if __name__ == "__main__":
    main()
