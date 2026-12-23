import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from src.analizador import (
    ErrorLecturaLog,
    RUTA_SALIDA,
    analizar_log,
    convertir_a_hora_colombia,
    contar_niveles,
    detectar_primer_error,
    enmascarar_datos_sensibles,
    generar_salida,
    leer_log,
    main,
)


class AnalizadorTests(unittest.TestCase):
    def test_cuenta_encabezados_y_no_contenido_multilinea(self) -> None:
        contenido = (
            "2026-10-17 02:31:14 ERROR Primer evento\n"
            "ERROR esto es parte del mensaje, no otro registro\n"
            "2026-10-17T03:00:00Z [INFO] Otro evento\n"
        )

        self.assertEqual(
            contar_niveles(contenido),
            {"DEBUG": 0, "INFO": 1, "WARN": 0, "ERROR": 1, "FATAL": 0},
        )

    def test_detecta_error_cronologicamente_mas_temprano(self) -> None:
        contenido = (
            "2026-10-17 03:00:00 ERROR Segundo cronológicamente\n"
            "2026-10-17 02:31:14 ERROR Primero cronológicamente\n"
        )

        self.assertEqual(
            detectar_primer_error(contenido),
            datetime(2026, 10, 17, 2, 31, 14, tzinfo=timezone.utc),
        )

    def test_convierte_a_colombia_y_analiza_log_vacio(self) -> None:
        fecha_utc = datetime(2026, 10, 17, 2, 31, 14, tzinfo=timezone.utc)
        hora_colombia = convertir_a_hora_colombia(fecha_utc)
        self.assertEqual(
            hora_colombia.strftime("%Y-%m-%d %H:%M:%S"), "2026-10-16 21:31:14"
        )

        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "vacio.log"
            ruta.write_text("", encoding="utf-8")
            resultado = analizar_log(ruta)

        self.assertIsNone(resultado["primer_error_utc"])
        self.assertIsNone(resultado["primer_error_colombia"])
        self.assertEqual(sum(resultado["conteo_niveles"].values()), 0)

    def test_devuelve_none_si_no_hay_error(self) -> None:
        self.assertIsNone(
            detectar_primer_error("2026-10-17 02:31:14 INFO Operación normal\n")
        )

    def test_informa_archivo_inexistente(self) -> None:
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "inexistente.log"
            with self.assertRaises(ErrorLecturaLog):
                leer_log(ruta)

    def test_enmascara_nombre(self) -> None:
        salida = enmascarar_datos_sensibles("nombre=NombreFicticio")
        self.assertEqual(salida, "nombre=[NOMBRE_ENMASCARADO]")

    def test_enmascara_nombre_con_espacios_y_campos_en_otro_orden(self) -> None:
        entrada = (
            "2031-01-02 03:04:05 UTC DEBUG paciente_id=DOC-FICTICIO "
            "nombre=Ana Nombre Ficticio dx=DX-FICTICIO valor=MONTO-FICTICIO"
        )

        salida = enmascarar_datos_sensibles(entrada)

        self.assertIn("nombre=[NOMBRE_ENMASCARADO]", salida)
        self.assertIn("paciente_id=[DOCUMENTO_ENMASCARADO]", salida)
        self.assertIn("dx=[DIAGNOSTICO_ENMASCARADO]", salida)
        self.assertIn("valor=MONTO-FICTICIO", salida)
        self.assertNotIn("Ana Nombre Ficticio", salida)

    def test_enmascara_documento(self) -> None:
        salida = enmascarar_datos_sensibles("paciente_id=DOC-FICTICIO-001")
        self.assertEqual(salida, "paciente_id=[DOCUMENTO_ENMASCARADO]")

    def test_enmascara_diagnostico(self) -> None:
        salida = enmascarar_datos_sensibles("dx=DX-FICTICIO-XYZ")
        self.assertEqual(salida, "dx=[DIAGNOSTICO_ENMASCARADO]")

    def test_conserva_campos_no_sensibles_y_etiquetas(self) -> None:
        entrada = (
            "2031-01-02 03:04:05 UTC DEBUG [worker-test] "
            "payload=FE-FICTICIO paciente_id=DOC-FICTICIO "
            "nombre=NombreFicticio dx=DX-FICTICIO valor=MONTO-FICTICIO"
        )

        salida = enmascarar_datos_sensibles(entrada)

        self.assertIn("2031-01-02 03:04:05 UTC DEBUG [worker-test]", salida)
        self.assertIn("payload=FE-FICTICIO", salida)
        self.assertIn("paciente_id=[DOCUMENTO_ENMASCARADO]", salida)
        self.assertIn("nombre=[NOMBRE_ENMASCARADO]", salida)
        self.assertIn("dx=[DIAGNOSTICO_ENMASCARADO]", salida)
        self.assertIn("valor=MONTO-FICTICIO", salida)

    def test_no_deja_valores_sensibles_originales_entre_registros(self) -> None:
        entradas = (
            "paciente_id=DOC-FICTICIO-001 nombre=PacienteUno dx=DX-UNO\n"
            "paciente_id=DOC-FICTICIO-002 nombre=PacienteDos dx=DX-DOS"
        )
        valores_sensibles = (
            "DOC-FICTICIO-001",
            "PacienteUno",
            "DX-UNO",
            "DOC-FICTICIO-002",
            "PacienteDos",
            "DX-DOS",
        )

        salida = enmascarar_datos_sensibles(entradas)

        for valor in valores_sensibles:
            with self.subTest(valor=valor):
                self.assertNotIn(valor, salida)

    def test_generar_salida_escribe_secciones_y_resultados_sinteticos(self) -> None:
        resultado = {
            "conteo_niveles": {
                "DEBUG": 2,
                "INFO": 20,
                "WARN": 4,
                "ERROR": 12,
                "FATAL": 1,
            },
            "primer_error_utc": "2031-01-02 03:04:05",
            "primer_error_colombia": "2031-01-01 22:04:05",
        }

        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "SALIDA.txt"
            generado = generar_salida(resultado, ruta)
            contenido = ruta.read_text(encoding="utf-8")

        self.assertEqual(generado, ruta)
        self.assertIn("ANEXO A — ANÁLISIS DE LOGS", contenido)
        self.assertIn("ANEXO B — MÉTRICAS DE BOTS", contenido)
        self.assertIn("ANEXO C — ESTADO DE COLAS", contenido)
        self.assertIn("DEBUG: 2", contenido)
        self.assertIn("ERROR: 12", contenido)
        self.assertIn("Primer ERROR UTC: 2031-01-02 03:04:05", contenido)
        self.assertIn("Primer ERROR Colombia (UTC-5): 2031-01-01 22:04:05", contenido)
        self.assertIn("Limitación:", contenido)
        for dato_sensible in ("DOC-FICTICIO", "NombreFicticio", "DX-FICTICIO"):
            self.assertNotIn(dato_sensible, contenido)

    def test_main_genera_salida_en_la_ruta_configurada(self) -> None:
        resultado = {
            "conteo_niveles": {
                "DEBUG": 1,
                "INFO": 0,
                "WARN": 0,
                "ERROR": 0,
                "FATAL": 0,
            },
            "primer_error_utc": None,
            "primer_error_colombia": None,
        }
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio) / "SALIDA.txt"
            with (
                patch("src.analizador.RUTA_SALIDA", ruta),
                patch("src.analizador.analizar_log", return_value=resultado),
                patch("sys.argv", ["analizador"]),
            ):
                codigo = main()

            self.assertEqual(codigo, 0)
            self.assertTrue(ruta.is_file())
            self.assertEqual(RUTA_SALIDA.name, "SALIDA.txt")


if __name__ == "__main__":
    unittest.main()