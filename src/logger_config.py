from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

# Configura un logger que escribe un archivo con timestamps y los imprime en consola
def configurar_logger(
    nombre_logger: str = "etl_airbnb",
    logs_dir: str | Path = "logs",
) -> logging.Logger:

# Se crea el directorio de logs si no existe
    directorio_logs = Path(logs_dir)
    directorio_logs.mkdir(parents=True, exist_ok=True)

# Se incluye un timestamp para evitar sobreescritura y facilitar la trazabilidad
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    logger_name = f"{nombre_logger}_{timestamp}"
    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if logger.handlers:
        return logger

# El formato incluye fecha, hora, nivel de log y mensaje
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

# El handler de archivos escribe en un nuevo archivo con timestamps, el handler de consola imprime en pantalla
    file_handler = logging.FileHandler(
        directorio_logs / f"log_{timestamp}.txt",
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger
