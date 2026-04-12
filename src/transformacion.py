import time

import numpy as np
import pandas as pd


class Transformacion:
    """
    Clase que aplica transformaciones a los DataFrames extraídos de MongoDB.
    """

    def __init__(self, logger):
        """
        Inicializa la transformación con un logger.

        Args:
            logger: Objeto logger para registrar eventos (debe tener métodos info, warning, error).
        """
        self.logger = logger
        self.transformations_log = []

    def _log(self, message: str, level: str = "INFO"):
        """Registra un mensaje en el logger y en la lista interna."""
        getattr(self.logger, level.lower())(message)
        self.transformations_log.append(f"{level}: {message}")

    # --------------------------------------------------------------
    # 1. Limpieza de valores nulos y duplicados
    # --------------------------------------------------------------
    def contar_faltantes(self, df: pd.DataFrame) -> pd.Series:
        """
        Cuenta valores faltantes considerando NaN, strings vacíos y 'None'.
        """
        def is_missing(series):
            return series.isna() | (series == '') | (series == 'None')
        return df.apply(lambda col: is_missing(col).sum())

    def eliminar_columnas_alto_faltante(self, df: pd.DataFrame, umbral: float = 50.0) -> pd.DataFrame:
        """
        Elimina columnas con porcentaje de faltantes mayor al umbral.
        """
        self._log(f"Eliminando columnas con >{umbral}% de valores faltantes")
        total_filas = len(df)
        missing_count = self.contar_faltantes(df)
        missing_percent = (missing_count / total_filas) * 100
        cols_a_eliminar = missing_percent[missing_percent > umbral].index.tolist()
        if cols_a_eliminar:
            df = df.drop(columns=cols_a_eliminar)
            self._log(f"Columnas eliminadas: {cols_a_eliminar}")
        else:
            self._log("No se eliminaron columnas por faltantes")
        return df

    def eliminar_duplicados(self, df: pd.DataFrame, subset: list = None) -> pd.DataFrame:
        """
        Elimina filas duplicadas.
        """
        antes = len(df)
        df = df.drop_duplicates(subset=subset)
        despues = len(df)
        self._log(f"Duplicados eliminados: {antes - despues} filas")
        return df

    # --------------------------------------------------------------
    # 2. Normalización de precios (aunque estén vacíos)
    # --------------------------------------------------------------
    def limpiar_precios(self, df: pd.DataFrame, columna: str = 'price') -> pd.DataFrame:
        """
        Normaliza precios: elimina símbolos $ y comas, convierte a float.
        Si la columna está completamente vacía, crea price_clean con NaN y registra advertencia.
        """
        self._log(f"Iniciando limpieza de precios en columna '{columna}'")

        if columna not in df.columns:
            self._log(f"Columna '{columna}' no encontrada. Se crea '{columna}_clean' con NaN.", "WARNING")
            df[f'{columna}_clean'] = np.nan
            return df

        # Verificar si hay datos no vacíos
        non_empty = df[columna].astype(str).str.strip().ne('') & df[columna].notna()
        if non_empty.sum() == 0:
            self._log(f"Columna '{columna}' está completamente vacía. No se puede limpiar. Se crea '{columna}_clean' con NaN.", "WARNING")
            df[f'{columna}_clean'] = np.nan
            return df

        # Si hay datos, proceder con limpieza usando .str.replace() vectorizado
        original_nulos = df[columna].isnull().sum()
        df[f'{columna}_clean'] = (
            df[columna]
            .astype(str)
            .str.replace(r'[\$,]', '', regex=True)
            .str.strip()
        )
        df[f'{columna}_clean'] = pd.to_numeric(df[f'{columna}_clean'], errors='coerce')
        nuevos_nulos = df[f'{columna}_clean'].isnull().sum()
        self._log(f"Precios: nulos originales={original_nulos}, después={nuevos_nulos}")
        return df

    def categorizar_precios(self, df: pd.DataFrame, columna: str = 'price_clean') -> pd.DataFrame:
        """
        Categoriza precios en rangos: 'bajo', 'medio', 'alto' (según percentiles).
        Si la columna no tiene datos válidos, asigna 'desconocido'.
        """
        self._log(f"Categorizando precios en columna '{columna}'")

        if columna not in df.columns or df[columna].isna().all():
            self._log("No hay datos de precio válidos. Asignando categoría 'desconocido'.", "WARNING")
            df['price_category'] = 'desconocido'
            return df

        # Calcular percentiles solo con datos no nulos
        datos_validos = df[columna].dropna()
        if len(datos_validos) == 0:
            df['price_category'] = 'desconocido'
            return df

        q1 = datos_validos.quantile(0.33)
        q2 = datos_validos.quantile(0.66)

        # Operacion vectorizada con np.select en lugar de .apply() fila por fila.
        # Esto es critico para colecciones grandes como Calendar (~10M filas):
        # .apply() con funcion Python toma minutos; np.select toma milisegundos.
        condiciones = [
            df[columna].isna(),
            df[columna] <= q1,
            df[columna] <= q2,
        ]
        categorias = ['desconocido', 'bajo', 'medio']
        df['price_category'] = np.select(condiciones, categorias, default='alto')

        self._log(f"Rangos de precio: bajo ≤ {q1:.2f}, medio ≤ {q2:.2f}, alto > {q2:.2f}")
        return df

    # --------------------------------------------------------------
    # 3. Conversión de fechas y derivación de variables
    # --------------------------------------------------------------
    def normalizar_fechas(self, df: pd.DataFrame, columna: str) -> pd.DataFrame:
        """
        Convierte columna de fechas a datetime y extrae año, mes, día.
        """
        self._log(f"Normalizando fechas en columna '{columna}'")
        df[columna] = pd.to_datetime(df[columna], errors='coerce')
        df[f'{columna}_year'] = df[columna].dt.year
        df[f'{columna}_month'] = df[columna].dt.month
        df[f'{columna}_day'] = df[columna].dt.day
        # Opcional: trimestre
        df[f'{columna}_quarter'] = df[columna].dt.quarter
        self._log(f"Se extrajeron año, mes, día y trimestre de {columna}")
        return df

    # --------------------------------------------------------------
    # 4. Tratamiento de campos anidados (amenities)
    # --------------------------------------------------------------
    def tratar_amenities(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Expande el campo 'amenities' (string con lista) a número de amenities.
        """
        self._log("Procesando campo 'amenities'")
        if 'amenities' not in df.columns:
            self._log("No se encontró columna 'amenities'", "WARNING")
            return df

        df['amenities_str'] = df['amenities'].astype(str).str.strip('{}').str.replace('"', '')
        df['amenities_list'] = df['amenities_str'].str.split(',')
        df['amenities_count'] = df['amenities_list'].apply(lambda x: len(x) if isinstance(x, list) else 0)
        df.drop(columns=['amenities_str', 'amenities_list'], inplace=True)
        self._log(f"Se creó 'amenities_count' con promedio {df['amenities_count'].mean():.1f}")
        return df

    # --------------------------------------------------------------
    # 5. Transformaciones específicas por colección
    # --------------------------------------------------------------
    def transformar_listings(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Aplica todas las transformaciones a Listings.
        """
        inicio = time.perf_counter()
        self._log("=== Transformando Listings ===", "INFO")
        # Limpieza de precios (aunque vacíos)
        df = self.limpiar_precios(df, 'price')
        df = self.categorizar_precios(df, 'price_clean')
        # Eliminar columnas con >50% faltantes
        df = self.eliminar_columnas_alto_faltante(df, umbral=50.0)
        # Desanidar amenities
        df = self.tratar_amenities(df)
        # Tratar minimum_nights (outliers) - convertir a numérico primero
        if 'minimum_nights' in df.columns:
            df['minimum_nights'] = pd.to_numeric(df['minimum_nights'], errors='coerce')
            antes_outliers = (df['minimum_nights'] > 100).sum()
            df['minimum_nights'] = df['minimum_nights'].clip(upper=100)
            self._log(f"Se limitaron {antes_outliers} valores de minimum_nights a 100")
        # Eliminar duplicados
        df = self.eliminar_duplicados(df, subset=['id'])
        self._log(
            f"Listings transformado: {df.shape[0]} filas, {df.shape[1]} columnas "
            f"en {time.perf_counter() - inicio:.1f}s"
        )
        return df

    def transformar_calendar(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transforma Calendar: fechas, disponibilidad, elimina columnas vacias.

        Aplica tipos de datos categoricos en columnas de baja cardinalidad
        (available, price_category) para reducir el consumo de memoria
        en un DataFrame de ~10M filas.
        """
        inicio = time.perf_counter()
        self._log("=== Transformando Calendar ===", "INFO")
        if 'date' in df.columns:
            df = self.normalizar_fechas(df, 'date')
        if 'available' in df.columns:
            df['available'] = df['available'].map({'t': True, 'f': False})
            self._log("Columna 'available' convertida a booleano")
        # Limpieza de precios (aunque estén vacíos)
        df = self.limpiar_precios(df, 'price')
        df = self.categorizar_precios(df, 'price_clean')
        # Optimizacion de memoria: columnas categoricas para baja cardinalidad
        if 'price_category' in df.columns:
            df['price_category'] = df['price_category'].astype('category')
            self._log("Columna 'price_category' convertida a tipo category")
        # Eliminar columnas con >50% faltantes (se eliminara price si esta vacía)
        df = self.eliminar_columnas_alto_faltante(df, umbral=50.0)
        df = self.eliminar_duplicados(df, subset=['listing_id', 'date'])
        self._log(
            f"Calendar transformado: {df.shape[0]} filas, {df.shape[1]} columnas "
            f"en {time.perf_counter() - inicio:.1f}s"
        )
        return df

    def transformar_reviews(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transforma Reviews: fechas, elimina nulos en reviewer_name.
        """
        inicio = time.perf_counter()
        self._log("=== Transformando Reviews ===", "INFO")
        if 'date' in df.columns:
            df = self.normalizar_fechas(df, 'date')
        antes = len(df)
        df = df.dropna(subset=['reviewer_name'])
        despues = len(df)
        self._log(f"Se eliminaron {antes - despues} filas por reviewer_name nulo")
        df = self.eliminar_duplicados(df, subset=['listing_id', 'reviewer_id', 'date'])
        self._log(
            f"Reviews transformado: {df.shape[0]} filas, {df.shape[1]} columnas "
            f"en {time.perf_counter() - inicio:.1f}s"
        )
        return df

    # --------------------------------------------------------------
    # 6. Método principal
    # --------------------------------------------------------------
    def ejecutar_transformacion(self, listings_df, calendar_df, reviews_df):
        """
        Ejecuta todas las transformaciones y retorna los DataFrames limpios.

        Listings y Reviews reciben .copy() porque son DataFrames pequenos y
        se pueden reutilizar en el scope del llamador. Calendar NO recibe
        .copy() para evitar duplicar ~2-4 GB en memoria con 10M filas;
        este DataFrame no se reutiliza despues de llamar esta funcion.
        """
        inicio_total = time.perf_counter()
        self._log("Iniciando proceso completo de transformacion", "INFO")
        listings_clean = self.transformar_listings(listings_df.copy())
        calendar_clean = self.transformar_calendar(calendar_df)
        reviews_clean = self.transformar_reviews(reviews_df.copy())
        self._log(
            f"Transformacion completada en {time.perf_counter() - inicio_total:.1f}s",
            "INFO",
        )
        return listings_clean, calendar_clean, reviews_clean

    def obtener_log(self):
        """Retorna el log de transformaciones como lista de strings."""
        return self.transformations_log