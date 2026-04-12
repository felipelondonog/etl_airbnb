from __future__ import annotations

import os
import re
import sqlite3

import pandas as pd


class Carga:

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

        try:
            with sqlite3.connect(self.db_path) as conn:
                self.df_listings.to_sql(
                    self.TABLA_LISTINGS,
                    conn,
                    if_exists="replace",
                    index=False,
                )
                self.logger.info(
                    "Tabla '%s' cargada en SQLite: %s filas",
                    self.TABLA_LISTINGS,
                    len(self.df_listings),
                )

                self.df_reviews.to_sql(
                    self.TABLA_REVIEWS,
                    conn,
                    if_exists="replace",
                    index=False,
                )
                self.logger.info(
                    "Tabla '%s' cargada en SQLite: %s filas",
                    self.TABLA_REVIEWS,
                    len(self.df_reviews),
                )

                self.logger.info("Cargando Calendar por lotes (chunksize=100000)...")
                self.df_calendar.to_sql(
                    self.TABLA_CALENDAR,
                    conn,
                    if_exists="replace",
                    index=False,
                    chunksize=100_000,
                )
                self.logger.info(
                    "Tabla '%s' cargada en SQLite: %s filas",
                    self.TABLA_CALENDAR,
                    len(self.df_calendar),
                )

        except Exception as error:
            self.logger.error("Error durante la carga en SQLite: %s", error)
            raise

    def verificar_carga(self) -> None:

        self.logger.info("Iniciando verificación de carga en SQLite")

        filas_esperadas = {
            self.TABLA_LISTINGS: len(self.df_listings),
            self.TABLA_REVIEWS: len(self.df_reviews),
            self.TABLA_CALENDAR: len(self.df_calendar),
        }

        try:
            with sqlite3.connect(self.db_path) as conn:
                for tabla, esperado in filas_esperadas.items():
                    cursor = conn.execute(f"SELECT COUNT(*) FROM {tabla}")
                    cargado = int(cursor.fetchone()[0])

                    if cargado == esperado:
                        self.logger.info(
                            "Verificación correcta para '%s': %s registros",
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
            self.logger.error("Error durante la verificación de carga: %s", error)
            raise

    def _exportar_dataframe_en_xlsx(
        self,
        dataframe: pd.DataFrame,
        ruta_archivo: str,
        prefijo_hoja: str,
    ) -> None:

        max_filas_datos = self.MAX_FILAS_EXCEL - 1
        total_filas = len(dataframe)

        if total_filas <= max_filas_datos:
            dataframe.to_excel(ruta_archivo, index=False, engine="openpyxl")
            return

        total_hojas = (total_filas + max_filas_datos - 1) // max_filas_datos
        self.logger.info(
            "El archivo '%s' excede el límite por hoja y se exportará en %s hojas.",
            ruta_archivo,
            total_hojas,
        )

        with pd.ExcelWriter(ruta_archivo, engine="openpyxl") as writer:
            for numero_hoja, inicio in enumerate(
                range(0, total_filas, max_filas_datos),
                start=1,
            ):
                fin = min(inicio + max_filas_datos, total_filas)
                hoja = f"{prefijo_hoja}_{numero_hoja}"
                dataframe.iloc[inicio:fin].to_excel(
                    writer,
                    index=False,
                    sheet_name=hoja,
                )
                self.logger.info(
                    "Hoja '%s' exportada con %s filas.",
                    hoja,
                    fin - inicio,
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
        for columna in columnas_texto:
            dataframe_sanitizado[columna] = dataframe_sanitizado[columna].map(
                self._sanear_texto_para_excel
            )

        dataframe_sanitizado.columns = [
            self._sanear_texto_para_excel(columna)
            if isinstance(columna, str)
            else columna
            for columna in dataframe_sanitizado.columns
        ]
        return dataframe_sanitizado

    def exportar_xlsx(self) -> None:

        exportaciones = {
            "listings_clean.xlsx": (self.df_listings, "listings"),
            "reviews_clean.xlsx": (self.df_reviews, "reviews"),
            "calendar_clean.xlsx": (self.df_calendar, "calendar"),
        }

        for nombre_archivo, (dataframe, prefijo_hoja) in exportaciones.items():
            ruta_archivo = os.path.join(self.output_dir, nombre_archivo)
            self.logger.info(
                "Exportando archivo XLSX '%s' con %s filas",
                ruta_archivo,
                len(dataframe),
            )

            try:
                dataframe_para_excel = self._sanear_dataframe_para_excel(dataframe)
                self._exportar_dataframe_en_xlsx(
                    dataframe=dataframe_para_excel,
                    ruta_archivo=ruta_archivo,
                    prefijo_hoja=prefijo_hoja,
                )
                self.logger.info("Archivo exportado correctamente: %s", ruta_archivo)
            except Exception as error:
                self.logger.error("Error al exportar '%s': %s", nombre_archivo, error)
                raise

    def ejecutar_carga_completa(self) -> None:

        self.logger.info("===== Iniciando proceso de CARGA =====")
        self.cargar_sqlite()
        self.verificar_carga()
        self.exportar_xlsx()
        self.logger.info("===== Proceso de CARGA finalizado correctamente =====")
