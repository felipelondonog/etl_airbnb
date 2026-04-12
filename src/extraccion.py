from __future__ import annotations

import logging
import time
from typing import Any, Iterator

import pandas as pd
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import PyMongoError

from conexion_mongodb import ConexionMongoDB


class Extraccion:
    def __init__(
        self,
        conexion: ConexionMongoDB,
        logger: logging.Logger,
        collections: tuple[str, ...] = ("Listings", "Reviews", "Calendar"),
        batch_size: int = 100_000,
    ) -> None:
        self.conexion = conexion
        self.logger = logger
        self.collections = collections
        self.batch_size = batch_size
        self.database: Database | None = None

    def conectar(self) -> Database:
        self.database = self.conexion.obtener_base_datos()
        return self.database

    def cerrar_conexion(self) -> None:
        self.conexion.cerrar()
        self.database = None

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

    @staticmethod
    def _normalizar_documentos(documents: list[dict[str, Any]]) -> pd.DataFrame:
        if not documents:
            return pd.DataFrame()

        dataframe = pd.json_normalize(documents)
        if "_id" in dataframe.columns:
            dataframe["_id"] = dataframe["_id"].astype(str)
        return dataframe

    @staticmethod
    def _iterar_lotes(
        cursor: Any, batch_size: int
    ) -> Iterator[list[dict[str, Any]]]:
        lote: list[dict[str, Any]] = []
        for documento in cursor:
            lote.append(documento)
            if len(lote) == batch_size:
                yield lote
                lote = []
        if lote:
            yield lote

    def extraer_coleccion(
        self,
        collection_name: str,
        query: dict[str, Any] | None = None,
        projection: dict[str, int] | None = None,
    ) -> pd.DataFrame:
        query = query or {}
        collection = self._obtener_coleccion(collection_name)

        try:
            inicio = time.perf_counter()
            cursor = collection.find(query, projection)
            chunks: list[pd.DataFrame] = []
            total_docs = 0

            for numero_lote, lote in enumerate(
                self._iterar_lotes(cursor, self.batch_size), start=1
            ):
                chunk_df = self._normalizar_documentos(lote)
                chunks.append(chunk_df)
                total_docs += len(chunk_df)
                self.logger.info(
                    "Coleccion %s -- lote %d: %d documentos acumulados (%.1fs)",
                    collection_name,
                    numero_lote,
                    total_docs,
                    time.perf_counter() - inicio,
                )

            if not chunks:
                dataframe = pd.DataFrame()
            else:
                dataframe = pd.concat(chunks, ignore_index=True)

            self.logger.info(
                "Coleccion %s extraida: %s registros, %s columnas en %.1fs",
                collection_name,
                len(dataframe),
                len(dataframe.columns),
                time.perf_counter() - inicio,
            )
            return dataframe

        except PyMongoError as error:
            self.logger.error(
                "Error durante la extraccion de la coleccion %s: %s",
                collection_name,
                error,
            )
            raise

    def extraer_todo(self) -> dict[str, pd.DataFrame]:
        dataframes: dict[str, pd.DataFrame] = {}

        for collection_name in self.collections:
            self.logger.info(
                "Iniciando extraccion de la coleccion: %s",
                collection_name,
            )
            dataframes[collection_name] = self.extraer_coleccion(collection_name)

        total_registros = sum(len(df) for df in dataframes.values())
        self.logger.info(
            "Extraccion finalizada. Colecciones: %s. Total registros: %s",
            len(dataframes),
            total_registros,
        )
        return dataframes

    def __enter__(self) -> "Extraccion":
        self.conectar()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.cerrar_conexion()
