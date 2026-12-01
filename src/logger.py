"""Registro de logs y leads.

Si en Secrets están `gcp_service_account` y `SHEET_ID`, escribe en Google
Sheets. Si no, guarda en archivos CSV locales (data/logs_local.csv), útil
para probar la app antes de tener la hoja.
"""

import csv
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from src import config

ZONA = ZoneInfo("America/Santiago")
RUTA_LOCAL = Path(__file__).resolve().parent.parent / "data"


def ahora() -> str:
    return datetime.now(ZONA).strftime("%Y-%m-%d %H:%M:%S")


class RegistroBase:
    destino = "base"

    def agregar_log(self, fila: dict):
        raise NotImplementedError

    def actualizar_log(self, ref, cambios: dict) -> None:
        raise NotImplementedError

    def agregar_lead(self, fila: dict) -> None:
        raise NotImplementedError


class RegistroSheets(RegistroBase):
    destino = "Google Sheets"

    def __init__(self, credenciales: dict, sheet_id: str):
        import gspread
        from google.oauth2.service_account import Credentials

        scopes = ["https://www.googleapis.com/auth/spreadsheets"]
        creds = Credentials.from_service_account_info(credenciales, scopes=scopes)
        libro = gspread.authorize(creds).open_by_key(sheet_id)
        self.logs = self._hoja(libro, config.HOJA_LOGS, config.COLUMNAS_LOGS)
        self.leads = self._hoja(libro, config.HOJA_LEADS, config.COLUMNAS_LEADS)

    @staticmethod
    def _hoja(libro, nombre, columnas):
        import gspread
        try:
            hoja = libro.worksheet(nombre)
        except gspread.WorksheetNotFound:
            hoja = libro.add_worksheet(title=nombre, rows=1000, cols=len(columnas))
        if hoja.row_values(1) != columnas:
            hoja.update(range_name="A1", values=[columnas])
        return hoja

    def agregar_log(self, fila: dict) -> int | None:
        valores = [fila.get(c, "") for c in config.COLUMNAS_LOGS]
        resp = self.logs.append_row(valores, value_input_option="RAW",
                                    table_range="A1")
        rango = resp.get("updates", {}).get("updatedRange", "")
        m = re.search(r"![A-Z]+(\d+)", rango)
        return int(m.group(1)) if m else None

    def actualizar_log(self, ref, cambios: dict) -> None:
        if not ref:
            return
        celdas = []
        for col, valor in cambios.items():
            idx = config.COLUMNAS_LOGS.index(col) + 1
            celdas.append({"range": f"{_letra(idx)}{ref}", "values": [[valor]]})
        if celdas:
            self.logs.batch_update(celdas, value_input_option="RAW")

    def agregar_lead(self, fila: dict) -> None:
        self.leads.append_row([fila.get(c, "") for c in config.COLUMNAS_LEADS],
                              value_input_option="RAW", table_range="A1")


def _letra(n: int) -> str:
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


class RegistroLocal(RegistroBase):
    destino = "archivo local (modo prueba)"

    def __init__(self, carpeta: Path = RUTA_LOCAL):
        carpeta.mkdir(parents=True, exist_ok=True)
        self.ruta_logs = carpeta / "logs_local.csv"
        self.ruta_leads = carpeta / "leads_local.csv"
        for ruta, cols in ((self.ruta_logs, config.COLUMNAS_LOGS),
                           (self.ruta_leads, config.COLUMNAS_LEADS)):
            if not ruta.exists():
                with ruta.open("w", newline="", encoding="utf-8") as fh:
                    csv.writer(fh).writerow(cols)

    def _filas(self) -> list[dict]:
        with self.ruta_logs.open(newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    def agregar_log(self, fila: dict) -> int:
        with self.ruta_logs.open("a", newline="", encoding="utf-8") as fh:
            csv.DictWriter(fh, fieldnames=config.COLUMNAS_LOGS).writerow(
                {c: fila.get(c, "") for c in config.COLUMNAS_LOGS})
        return len(self._filas()) - 1  # índice de la fila de datos

    def actualizar_log(self, ref, cambios: dict) -> None:
        if ref is None:
            return
        filas = self._filas()
        if 0 <= ref < len(filas):
            filas[ref].update({k: str(v) for k, v in cambios.items()})
            with self.ruta_logs.open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=config.COLUMNAS_LOGS)
                w.writeheader()
                w.writerows(filas)

    def agregar_lead(self, fila: dict) -> None:
        with self.ruta_leads.open("a", newline="", encoding="utf-8") as fh:
            csv.DictWriter(fh, fieldnames=config.COLUMNAS_LEADS).writerow(
                {c: fila.get(c, "") for c in config.COLUMNAS_LEADS})


def crear_registro(secretos) -> RegistroBase:
    try:
        cred = secretos.get("gcp_service_account")
        sheet_id = secretos.get("SHEET_ID")
    except Exception:
        cred, sheet_id = None, None
    if cred and sheet_id:
        return RegistroSheets(dict(cred), sheet_id)
    return RegistroLocal()
