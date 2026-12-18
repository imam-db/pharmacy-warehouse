"""Tulis hasil analisis sebagai JSON kontrak situs v1 (lihat vvizh-warehouse ADR 0002).

Nilai disimpan mentah, tanpa format tampilan. Keluarannya deterministik: kunci terurut, tanpa waktu jam dinding,
satu baris data per baris teks supaya diff di git mudah dibaca.
"""

from __future__ import annotations

import datetime as dt
import decimal
import json
import math
from pathlib import Path

SCHEMA_VERSION = "1.0"
ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "export"
FLOAT_DIGITS = 6  # cukup untuk tampilan; membuang derau penjumlahan paralel di digit terakhir


def jsonable(value: object) -> object:
    """Ubah nilai DuckDB/psycopg menjadi nilai JSON mentah."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, decimal.Decimal):
        if not value.is_finite():
            return None
        return int(value) if value == value.to_integral_value() else jsonable(float(value))
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        rounded = round(value, FLOAT_DIGITS)
        return 0.0 if rounded == 0 else rounded
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    return str(value)


def table(title: str, columns: list[str], types: list[str], rows: list[tuple]) -> dict:
    return {
        "title": title,
        "columns": [{"name": name, "type": str(kind)} for name, kind in zip(columns, types, strict=True)],
        "rows": [[jsonable(v) for v in row] for row in rows],
    }


def result(analysis_id: str, slug: str, sql_path: str, tables: list[dict]) -> dict:
    return {"schema_version": SCHEMA_VERSION, "id": analysis_id, "slug": slug, "sql_path": sql_path, "tables": tables}


def dumps(obj: object, indent: int = 0) -> str:
    """JSON berindentasi; list dan objek yang hanya berisi skalar (mis. satu baris data) dicetak dalam satu baris."""
    pad, inner = "  " * indent, "  " * (indent + 1)
    if isinstance(obj, dict):
        if all(not isinstance(v, (dict, list)) for v in obj.values()):
            return json.dumps(obj, ensure_ascii=False, sort_keys=True)
        items = [f"{inner}{json.dumps(k, ensure_ascii=False)}: {dumps(obj[k], indent + 1)}" for k in sorted(obj)]
        return "{\n" + ",\n".join(items) + "\n" + pad + "}"
    if isinstance(obj, list):
        if all(not isinstance(v, (dict, list)) for v in obj):
            return json.dumps(obj, ensure_ascii=False)
        return "[\n" + ",\n".join(inner + dumps(v, indent + 1) for v in obj) + "\n" + pad + "]"
    return json.dumps(obj, ensure_ascii=False)


def write(path: Path, obj: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumps(obj) + "\n", encoding="utf-8", newline="\n")
    return path
