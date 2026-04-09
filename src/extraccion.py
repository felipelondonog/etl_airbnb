from __future__ import annotations

import logging
from typing import Any

import pandas as pd
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import PyMongoError

from conexion_mongodb import ConexionMongoDB

# Clase de extraccion de datos desde MongoDB, realiza la lectura de las colecciones y las transforma a DataFrames
class Extraccion:
    def __init__(
        self,
        conexion: ConexionMongoDB,
        logger: logging.Logger,
        collections: tuple[str, ...] = ("Listings", "Reviews", "Calendar"),
    ) -> None:
        self.conexion = conexion
        self.logger = logger
        self.collections = collections
        self.database: Database | None = None

# Conecta a MongoDB y obtiene la base de datos, se guarda la referencia en self.database para evitar redundancia
    def conectar(self) -> Database:
        self.database = self.conexion.obtener_base_datos()
        return self.database

# Cierra la conexion a MongoDB
    def cerrar_conexion(self) -> None:
        self.conexion.cerrar()
        self.database = None

# Valida que la coleccion exista antes de consultarla
    def _obtener_coleccion(self, collection_name: str) -> Collection:
        if self.database is None:
            self.conectar()

        assert self.database is not None
        available_collections = self.database.list_collection_names()

        if collection_name not in available_collections:
            message = (
                f"La coleccion '{collection_name}' no existe en la base "
                f"de datos '{self.conexion.database_name}'."
            )
            self.logger.error(message)
            raise ValueError(message)

        return self.database[collection_name]

# Normaliza la lista de documentos MongoDB a un DataFrame, convierte el campo _id a texto para evitar problemas
    @staticmethod
    def _normalizar_documentos(documents: list[dict[str, Any]]) -> pd.DataFrame:
        if not documents:
            return pd.DataFrame()

        dataframe = pd.json_normalize(documents)
        if "_id" in dataframe.columns:
            dataframe["_id"] = dataframe["_id"].astype(str)
        return dataframe

# Extrae una coleccion concreta desde MongoDB, con opcion de filtro y seleccion de campos
    def extraer_coleccion(
        self,
        # Nombre de la coleccion a consultar
        collection_name: str,
        # Filtro opcional en MongoDB, si no se envia se traen todos los documentos
        query: dict[str, Any] | None = None,
        # Opcion de seleccion de campos, por defecto trae todos los campos disponibles
        projection: dict[str, int] | None = None,
    ) -> pd.DataFrame:

        query = query or {}
        collection = self._obtener_coleccion(collection_name)

        try:
            # Se convierte el cursor a una lista para materializar los documentos y luego transformarlos en un DataFrame
            documents = list(collection.find(query, projection))
            dataframe = self._normalizar_documentos(documents)

            self.logger.info(
                "Coleccion %s extraida correctamente. Registros obtenidos: %s",
                collection_name,
                len(dataframe),
            )
            self.logger.info(
                "Columnas detectadas en %s: %s",
                collection_name,
                len(dataframe.columns),
            )
            return dataframe
        except PyMongoError as error:
            self.logger.error(
                "Error durante la extraccion de la coleccion %s: %s",
                collection_name,
                error,
            )
            raise

# Extrae todas las colecciones definidas en el constructor y las devuelve en un diccionario
    def extraer_todo(self) -> dict[str, pd.DataFrame]:
        
        dataframes: dict[str, pd.DataFrame] = {}

        for collection_name in self.collections:
            self.logger.info(
                "Iniciando extraccion de la coleccion: %s",
                collection_name,
            )
            dataframes[collection_name] = self.extraer_coleccion(collection_name)

        total_registros = sum(len(dataframe) for dataframe in dataframes.values())
        self.logger.info(
            "Extraccion finalizada. Colecciones procesadas: %s. Total de registros: %s",
            len(dataframes),
            total_registros,
        )
        return dataframes

# Permite usar la clase dentro de un bloque ``with`` para asegurar el manejo correcto de la conexion
    def __enter__(self) -> "Extraccion":
        self.conectar()
        return self

# Asegura que la conexion se cierre al terminar el bloque ``with``.
    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.cerrar_conexion()
