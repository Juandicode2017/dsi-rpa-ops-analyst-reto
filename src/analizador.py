"""Análisis básico de niveles y primer error en un archivo de log."""

from __future__ import annotations # esta parte evalúa anotaciones de tipo como texto (evita errores de referencia adelantada)

import argparse # lee argumentos por línea de comandos (CLI)
import re # Son expresiones regulares para buscar/validar patrones
import sys # acceso al entorno/salida del sistema (ej codigos de salida)
from datetime import datetime, timedelta, timezone # fechas, horas, deltas y zonas horarias
from pathlib import Path # manejo limpio de rutas de archivos y directorios
from typing import Optional, TypedDict # tipado estatico para valores opcionales y diccionarios con tipos fijos


NIVELES = ("DEBUG", "INFO", "WARN", "ERROR", "FATAL")
UTC = timezone.utc
HORA_COLOMBIA = timezone(timedelta(hours=-5), name="Colombia (UTC-5)")
RUTA_LOG_PREDETERMINADA = (
    Path(__file__).resolve().parent.parent / "anexos" / "anexo_a_logs.log"
)
RUTA_SALIDA = Path(__file__).resolve().parent.parent / "SALIDA.txt"

_PATRON_REGISTRO = re.compile(
    r"^\s*\[?"
    r"(?P<fecha>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}"
    r"(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?)"
    r"\]?\s*(?:UTC\s*)?(?:[-|]\s*)?\[?"
    r"(?P<nivel>DEBUG|INFO|WARN|ERROR|FATAL)\]?"
    r"(?=\s|:|-|\||$)",
    re.IGNORECASE,
)

_PATRON_DATO_SENSIBLE = re.compile(
    r"(?<![\w])(?P<campo>paciente_id|nombre|dx)="
    r"(?P<valor>\S(?:.*?\S)?)"
    r"(?=[ \t]+[\w.-]+=|[ \t]*$)",
    re.IGNORECASE | re.MULTILINE,
)
_MARCADORES_SENSIBLES = {
    "paciente_id": "[DOCUMENTO_ENMASCARADO]",
    "nombre": "[NOMBRE_ENMASCARADO]",
    "dx": "[DIAGNOSTICO_ENMASCARADO]",
}


class ResultadoAnalisis(TypedDict):
    """Estructura de salida del análisis del log."""

    conteo_niveles: dict[str, int]
    primer_error_utc: Optional[str]
    primer_error_colombia: Optional[str]


class ErrorLecturaLog(Exception):
    """Indica que el archivo de log no pudo leerse."""


def leer_log(ruta: str | Path) -> str:
    """Lee el archivo en UTF-8, usando Latin-1 si el contenido no es UTF-8."""
    archivo = Path(ruta)
    try:
        return archivo.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        try:
            return archivo.read_text(encoding="latin-1")
        except OSError as error:
            raise ErrorLecturaLog(f"No se pudo leer el archivo: {archivo}") from error
    except OSError as error:
        raise ErrorLecturaLog(f"No se pudo leer el archivo: {archivo}") from error


def contar_niveles(contenido: str) -> dict[str, int]:
    """Cuenta niveles únicamente en encabezados de registro con fecha y hora."""
    conteos = {nivel: 0 for nivel in NIVELES}
    for linea in contenido.splitlines():
        coincidencia = _PATRON_REGISTRO.match(linea)
        if coincidencia:
            nivel = coincidencia.group("nivel").upper()
            conteos[nivel] += 1
    return conteos


def _fecha_registro(fecha: str) -> datetime:
    """Interpreta la fecha de un encabezado y la normaliza a UTC."""
    valor = fecha.replace(",", ".")
    if valor.endswith("Z"):
        valor = f"{valor[:-1]}+00:00"
    instante = datetime.fromisoformat(valor)
    if instante.tzinfo is None:
        instante = instante.replace(tzinfo=UTC)
    return instante.astimezone(UTC)


def detectar_primer_error(contenido: str) -> Optional[datetime]:
    """Devuelve el ERROR cronológicamente más temprano, normalizado a UTC."""
    errores: list[datetime] = []
    for linea in contenido.splitlines():
        coincidencia = _PATRON_REGISTRO.match(linea)
        if coincidencia and coincidencia.group("nivel").upper() == "ERROR":
            try:
                errores.append(_fecha_registro(coincidencia.group("fecha")))
            except ValueError as error:
                raise ValueError(
                    "El encabezado de un registro ERROR contiene una fecha inválida."
                ) from error
    return min(errores) if errores else None


def convertir_a_hora_colombia(fecha_utc: datetime) -> datetime:
    """Convierte una fecha UTC a Colombia (UTC-5), sin horario de verano."""
    if fecha_utc.tzinfo is None:
        fecha_utc = fecha_utc.replace(tzinfo=UTC)
    return fecha_utc.astimezone(HORA_COLOMBIA)


def analizar_log(ruta: str | Path) -> ResultadoAnalisis:
    """Lee el log y devuelve conteos y la primera fecha ERROR en ambas zonas."""
    contenido = leer_log(ruta)
    primer_error = detectar_primer_error(contenido)
    if primer_error is None:
        return {
            "conteo_niveles": contar_niveles(contenido),
            "primer_error_utc": None,
            "primer_error_colombia": None,
        }

    hora_colombia = convertir_a_hora_colombia(primer_error)
    formato = "%Y-%m-%d %H:%M:%S"
    return {
        "conteo_niveles": contar_niveles(contenido),
        "primer_error_utc": primer_error.strftime(formato),
        "primer_error_colombia": hora_colombia.strftime(formato),
    }


def enmascarar_datos_sensibles(contenido: str) -> str:
    """Enmascara campos conocidos hasta el siguiente campo clave=valor o fin de línea.

    El formato no permite distinguir datos adicionales de nombres si aparecen
    después del último campo sin otra etiqueta; en ese caso se enmascara el
    resto de esa línea para no dejar expuesto el valor.
    """

    def reemplazar(coincidencia: re.Match[str]) -> str:
        campo = coincidencia.group("campo")
        marcador = _MARCADORES_SENSIBLES[campo.lower()]
        return f"{campo}={marcador}"

    return _PATRON_DATO_SENSIBLE.sub(reemplazar, contenido)


def generar_salida(
    resultado_anexo_a: Optional[ResultadoAnalisis],
    ruta_salida: str | Path | None = None,
    error_anexo_a: bool = False,
) -> Path:
    """Escribe el reporte UTF-8 en la ruta indicada, sin incluir mensajes del log."""
    lineas = ["ANEXO A — ANÁLISIS DE LOGS"]
    if error_anexo_a:
        lineas.append("Análisis no disponible: el archivo de logs no pudo procesarse.")
    elif resultado_anexo_a is not None:
        conteos = resultado_anexo_a["conteo_niveles"]
        lineas.extend(
            f"{nivel}: {conteos[nivel]}" for nivel in NIVELES
        )
        fecha_utc = resultado_anexo_a["primer_error_utc"]
        fecha_colombia = resultado_anexo_a["primer_error_colombia"]
        lineas.append(
            f"Primer ERROR UTC: {fecha_utc or 'No se encontraron errores.'}"
        )
        lineas.append(
            "Primer ERROR Colombia (UTC-5): "
            f"{fecha_colombia or 'No se encontraron errores.'}"
        )
        lineas.append(
            "Datos sensibles: no se incluyen mensajes ni valores de pacientes."
        )
        lineas.append(
            "Limitación: se cuentan solo los registros disponibles; "
            "las 187 líneas resumidas no se reconstruyen."
        )
    else:
        lineas.append("Análisis no disponible: no se recibieron resultados.")

    lineas.extend(
        [
            "",
            "ANEXO B — MÉTRICAS DE BOTS",
            "Análisis no disponible: las métricas CSV no están implementadas.",
            "",
            "ANEXO C — ESTADO DE COLAS",
            "Análisis no disponible: el análisis de colas no está implementado.",
        ]
    )

    destino = RUTA_SALIDA if ruta_salida is None else Path(ruta_salida)
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return destino


def main() -> int:
    """Presenta el análisis en consola y genera SALIDA.txt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "ruta",
        nargs="?",
        type=Path,
        default=RUTA_LOG_PREDETERMINADA,
        help="ruta del log (por defecto: anexos/anexo_a_logs.log)",
    )
    argumentos = parser.parse_args()

    error_anexo_a = False
    try:
        resultado = analizar_log(argumentos.ruta)
    except ErrorLecturaLog:
        resultado = None
        error_anexo_a = True

    try:
        destino = generar_salida(
            resultado,
            ruta_salida=RUTA_SALIDA,
            error_anexo_a=error_anexo_a,
        )
    except OSError:
        print("No se pudo escribir SALIDA.txt.", file=sys.stderr)
        return 1

    if error_anexo_a:
        print("No se pudo procesar el archivo de logs.", file=sys.stderr)
        return 1

    for nivel in NIVELES:
        print(f"{nivel}: {resultado['conteo_niveles'][nivel]}")

    if resultado["primer_error_utc"] is None:
        print("Primer ERROR: no se encontraron errores.")
    else:
        print(f"Primer ERROR UTC: {resultado['primer_error_utc']}")
        print(
            "Primer ERROR Colombia (UTC-5): "
            f"{resultado['primer_error_colombia']}"
        )
    print(f"Reporte generado: {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())