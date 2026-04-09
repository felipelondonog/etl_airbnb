from __future__ import annotations

import logging

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

# Clase de conexión a MongoDB, gestiona la apertura y cierre de la conexión
class ConexionMongoDB:

    def __init__(
        self,
        uri: str,
        database_name: str,
        logger: logging.Logger,
        timeout_ms: int = 5000,
    ) -> None:
        self.uri = uri
        self.database_name = database_name
        self.logger = logger
        self.timeout_ms = timeout_ms
        self.client: MongoClient | None = None
        self.database: Database | None = None

# Abre la conexión, valida acceso con ping y devuelve la base de datos
    def conectar(self) -> Database:
        try:
            self.client = MongoClient(self.uri, serverSelectionTimeoutMS=self.timeout_ms)
            self.client.admin.command("ping")
            self.database = self.client[self.database_name]
            self.logger.info(
                "Conexion exitosa a la BD: %s",
                self.database_name,
            )
            return self.database
        except PyMongoError as error:
            self.logger.error("No fue posible conectarse con la BD: %s", error)
            raise

# Devuelve la base de datos activa, si no existe se conecta primero
    def obtener_base_datos(self) -> Database:
        if self.database is None:
            return self.conectar()
        return self.database

# Cierra la conexión a MongoDB si está abierta
    def cerrar(self) -> None:
        if self.client is not None:
            self.client.close()
            self.logger.info("Conexion a MongoDB cerrada correctamente.")
            self.client = None
            self.database = None
