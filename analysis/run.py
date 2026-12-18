"""Jalankan analysis/NN_*.sql terhadap warehouse DuckDB dan tulis hasilnya ke analysis/results/.

Satu file .sql boleh berisi beberapa query; setiap query diakhiri `;` di akhir baris kode. Setiap query menjadi satu tabel
markdown di results/NN_*.md, didahului komentar `-- ` tepat di atasnya sebagai judul. Hasil yang sama, dengan nilai
mentah, juga ditulis ke export/results/NN.json untuk situs warehouse.vvizh.com (analysis/jsonout.py).
Jalankan dari root repo setelah `dbt build`:

    uv run python analysis/run.py            # semua
    uv run python analysis/run.py 04 07      # hanya nomor tertentu
"""

from __future__ import annotations

import datetime as dt
import decimal
import os
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))  # root repo, supaya analysis.jsonout bisa diimpor

from analysis import jsonout  # noqa: E402
MAX_ROWS = 40


def fmt(value: object) -> str:
    """Format angka gaya Indonesia (titik ribuan, koma desimal)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "ya" if value else "tidak"
    if isinstance(value, int) or (isinstance(value, decimal.Decimal) and value == value.to_integral()):
        return f"{int(value):,}".replace(",", ".")
    if isinstance(value, (decimal.Decimal, float)):
        text = f"{float(value):,.2f}".rstrip("0").rstrip(".") if abs(float(value)) < 1000 else f"{float(value):,.1f}"
        return text.replace(",", "_").replace(".", ",").replace("_", ".")
    if isinstance(value, dt.datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value).replace("|", "\\|")


def to_markdown(columns: list[str], rows: list[tuple]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "|" + " --- |" * len(columns)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in rows[:MAX_ROWS]]
    if len(rows) > MAX_ROWS:
        lines.append(f"\n_{len(rows) - MAX_ROWS} baris lain tidak ditampilkan._")
    return "\n".join(lines)


def split(sql: str) -> list[tuple[str, str]]:
    """Pecah file menjadi (judul, query). Query berakhir di baris kode (bukan komentar) yang diakhiri `;`.
    Judul = baris komentar pertama milik query itu."""
    out, current = [], []
    for line in sql.splitlines() + [";"]:
        current.append(line)
        if not line.lstrip().startswith("--") and line.rstrip().endswith(";"):
            comments = [ln.strip()[3:] for ln in current if ln.lstrip().startswith("-- ")]
            body = "\n".join(ln for ln in current if not ln.lstrip().startswith("--")).strip().rstrip(";").strip()
            if body:
                out.append((comments[0] if comments else "", body))
            current = []
    return out


def main(only: list[str]) -> None:
    con = duckdb.connect(os.environ.get("PHARMACY_DUCKDB_PATH", "data/pharmacy.duckdb"), read_only=True)
    for path in sorted(HERE.glob("[0-9][0-9]_*.sql")):
        if only and path.name[:2] not in only:
            continue
        parts = [f"# {path.stem}", "", f"SQL: [`{path.name}`](../{path.name})", ""]
        tables = []
        for title, query in split(path.read_text(encoding="utf-8")):
            rel = con.sql(query)
            rows = rel.fetchall()
            parts += [f"## {title}", "", to_markdown(rel.columns, rows), ""]
            tables.append(jsonout.table(title, rel.columns, rel.types, rows))
        analysis_id, slug = path.stem[:2], path.stem[3:]
        jsonout.write(
            jsonout.EXPORT / "results" / f"{analysis_id}.json",
            jsonout.result(analysis_id, slug, f"analysis/{path.name}", tables),
        )
        out = HERE / "results" / f"{path.stem}.md"
        out.parent.mkdir(exist_ok=True)
        out.write_text("\n".join(parts), encoding="utf-8", newline="\n")
        print(f"{path.name} -> {out.relative_to(HERE.parent).as_posix()}")


if __name__ == "__main__":
    main(sys.argv[1:])
