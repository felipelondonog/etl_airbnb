from __future__ import annotations

import os
import re
import sqlite3
import time

import pandas as pd


class Carga:
    """
    Clase responsable de la etapa de Carga del proceso ETL.

    Inserta los DataFrames transformados en una base de datos SQLite,
    verifica la integridad de los registros cargados y exporta los datos
    a archivos XLSX. Todos los eventos principales se registran en logs.

    Atributos de clase
    ------------------
    TABLA_LISTINGS : str
        Nombre de la tabla SQLite para Listings.
    TABLA_REVIEWS : str
        Nombre de la tabla SQLite para Reviews.
    TABLA_CALENDAR : str
        Nombre de la tabla SQLite para Calendar.
    MAX_FILAS_EXCEL : int
        Limite de filas por hoja en Excel (1.048.576).
    PATRON_CARACTERES_ILEGALES_EXCEL : re.Pattern
        Patron regex para eliminar caracteres de control ilegales en Excel.
    """

    TABLA_LISTINGS = "listings_clean"
    TABLA_REVIEWS = "reviews_clean"
    TABLA_CALENDAR = "calendar_clean"
    MAX_FILAS_EXCEL = 1_048_576
    PATRON_CARACTERES_ILEGALES_EXCEL = re.compile(r"[\x00-\x08\x0B-\x0C\x0E-\x1F]")

    def __init__(
        self,
        df_listings: pd.DataFrame,
        df_reviews: pd.DataFrame,
        df_calendar: pd.DataFrame,
        logger,
        db_path: str = "output/airbnb.db",
        output_dir: str = "output",
    ) -> None:
        self.df_listings = df_listings
        self.df_reviews = df_reviews
        self.df_calendar = df_calendar
        self.logger = logger
        self.db_path = db_path
        self.output_dir = output_dir

        os.makedirs(self.output_dir, exist_ok=True)

    def cargar_sqlite(self) -> None:

        self.logger.info("Iniciando carga en SQLite: %s", self.db_path)
        inicio_total = time.perf_counter()

        try:
            with sqlite3.connect(self.db_path) as conn:
                inicio = time.perf_counter()
                self.df_listings.to_sql(
                    self.TABLA_LISTINGS,
                    conn,
                    if_exists="replace",
                    index=False,
                    chunksize=100_000,
                )
                self.logger.info(
                    "Tabla '%s' cargada: %s filas en %.1fs",
                    self.TABLA_LISTINGS,
                    len(self.df_listings),
                    time.perf_counter() - inicio,
                )

                inicio = time.perf_counter()
                self.df_reviews.to_sql(
                    self.TABLA_REVIEWS,
                    conn,
                    if_exists="replace",
                    index=False,
                    chunksize=100_000,
                )
                self.logger.info(
                    "Tabla '%s' cargada: %s filas en %.1fs",
                    self.TABLA_REVIEWS,
                    len(self.df_reviews),
                    time.perf_counter() - inicio,
                )

                self.logger.info(
                    "Cargando Calendar por lotes (chunksize=100.000, %s filas)...",
                    len(self.df_calendar),
                )
                inicio = time.perf_counter()
                self.df_calendar.to_sql(
                    self.TABLA_CALENDAR,
                    conn,
                    if_exists="replace",
                    index=False,
                    chunksize=100_000,
                )
                self.logger.info(
                    "Tabla '%s' cargada: %s filas en %.1fs",
                    self.TABLA_CALENDAR,
                    len(self.df_calendar),
                    time.perf_counter() - inicio,
                )

        except Exception as error:
            self.logger.error("Error durante la carga en SQLite: %s", error)
            raise

        self.logger.info(
            "Carga SQLite completada en %.1fs",
            time.perf_counter() - inicio_total,
        )

    def verificar_carga(self) -> None:

        self.logger.info("Iniciando verificacion de carga en SQLite")

        filas_esperadas = {
            self.TABLA_LISTINGS: len(self.df_listings),
            self.TABLA_REVIEWS: len(self.df_reviews),
            self.TABLA_CALENDAR: len(self.df_calendar),
        }

        try:
            with sqlite3.connect(self.db_path) as conn:
                for tabla, esperado in filas_esperadas.items():
                    cursor = conn.execute(
                        "SELECT COUNT(*) FROM " + tabla  # noqa: S608
                    )
                    cargado = int(cursor.fetchone()[0])

                    if cargado == esperado:
                        self.logger.info(
                            "Verificacion correcta para '%s': %s registros",
                            tabla,
                            cargado,
                        )
                    else:
                        self.logger.warning(
                            "Discrepancia en '%s': esperados=%s, cargados=%s",
                            tabla,
                            esperado,
                            cargado,
                        )

        except Exception as error:
            self.logger.error("Error durante la verificacion de carga: %s", error)
            raise

    def _exportar_dataframe_en_xlsx(
        self,
        dataframe: pd.DataFrame,
        ruta_archivo: str,
        prefijo_hoja: str,
    ) -> None:
        max_filas_datos = self.MAX_FILAS_EXCEL - 1
        total_filas = len(dataframe)
        writer_options = {"options": {"strings_to_urls": False}}

        if total_filas <= max_filas_datos:
            inicio = time.perf_counter()
            with pd.ExcelWriter(
                ruta_archivo, engine="xlsxwriter", engine_kwargs=writer_options
            ) as writer:
                dataframe.to_excel(writer, index=False, sheet_name=prefijo_hoja[:31])
            self.logger.info(
                "Archivo '%s' escrito con %s filas en %.1fs",
                ruta_archivo,
                total_filas,
                time.perf_counter() - inicio,
            )
            return

        total_hojas = (total_filas + max_filas_datos - 1) // max_filas_datos
        self.logger.info(
            "El DataFrame supera el limite por hoja. Se exportara en %s hojas.",
            total_hojas,
        )

        inicio_total = time.perf_counter()
        with pd.ExcelWriter(
            ruta_archivo, engine="xlsxwriter", engine_kwargs=writer_options
        ) as writer:
            for numero_hoja, inicio_fila in enumerate(
                range(0, total_filas, max_filas_datos),
                start=1,
            ):
                fin_fila = min(inicio_fila + max_filas_datos, total_filas)
                nombre_hoja = f"{prefijo_hoja}_{numero_hoja}"
                inicio = time.perf_counter()
                dataframe.iloc[inicio_fila:fin_fila].to_excel(
                    writer,
                    index=False,
                    sheet_name=nombre_hoja,
                )
                self.logger.info(
                    "Hoja '%s' exportada: %s filas [%s/%s] en %.1fs",
                    nombre_hoja,
                    fin_fila - inicio_fila,
                    numero_hoja,
                    total_hojas,
                    time.perf_counter() - inicio,
                )

        self.logger.info(
            "Exportacion multi-hoja completada en %.1fs",
            time.perf_counter() - inicio_total,
        )

    @classmethod
    def _sanear_texto_para_excel(cls, valor: object) -> object:
        if isinstance(valor, str):
            return cls.PATRON_CARACTERES_ILEGALES_EXCEL.sub("", valor)
        return valor

    def _sanear_dataframe_para_excel(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        columnas_texto = dataframe.select_dtypes(include=["object", "string"]).columns
        if len(columnas_texto) == 0:
            return dataframe

        dataframe_sanitizado = dataframe.copy(deep=False)
        patron = self.PATRON_CARACTERES_ILEGALES_EXCEL.pattern

        for columna in columnas_texto:
            dataframe_sanitizado[columna] = (
                dataframe_sanitizado[columna]
                .astype(str)
                .str.replace(patron, "", regex=True)
            )

        dataframe_sanitizado.columns = [
            self.PATRON_CARACTERES_ILEGALES_EXCEL.sub("", col)
            if isinstance(col, str)
            else col
            for col in dataframe_sanitizado.columns
        ]
        return dataframe_sanitizado

    def exportar_xlsx(self) -> None:

        exportaciones = {
            "listings_clean.xlsx": (self.df_listings, "listings"),
            "reviews_clean.xlsx": (self.df_reviews, "reviews"),
            "calendar_clean.xlsx": (self.df_calendar, "calendar"),
        }

        inicio_total = time.perf_counter()

        for nombre_archivo, (dataframe, prefijo_hoja) in exportaciones.items():
            ruta_archivo = os.path.join(self.output_dir, nombre_archivo)
            self.logger.info(
                "Exportando '%s' (%s filas)...",
                nombre_archivo,
                len(dataframe),
            )

            try:
                inicio = time.perf_counter()
                dataframe_para_excel = self._sanear_dataframe_para_excel(dataframe)
                self.logger.info(
                    "Saneamiento de '%s' completado en %.1fs",
                    nombre_archivo,
                    time.perf_counter() - inicio,
                )
                self._exportar_dataframe_en_xlsx(
                    dataframe=dataframe_para_excel,
                    ruta_archivo=ruta_archivo,
                    prefijo_hoja=prefijo_hoja,
                )
                self.logger.info("Archivo exportado correctamente: %s", ruta_archivo)
            except Exception as error:
                self.logger.error("Error al exportar '%s': %s", nombre_archivo, error)
                raise

        self.logger.info(
            "Exportacion XLSX total completada en %.1fs",
            time.perf_counter() - inicio_total,
        )

    def ejecutar_carga_completa(self) -> None:
        inicio_total = time.perf_counter()
        self.logger.info("===== Iniciando proceso de CARGA =====")
        self.cargar_sqlite()
        self.verificar_carga()
        self.exportar_xlsx()
        self.logger.info(
            "===== Proceso de CARGA finalizado en %.1fs =====",
            time.perf_counter() - inicio_total,
        )
