"""Run analysis/NN_*.sql against the DuckDB warehouse and write the results to analysis/results/.

One .sql file may hold several queries; each query ends with `;` at the end of a code line. Each query becomes one
markdown table in results/NN_*.md, preceded by the `-- ` comment right above it as its title. The same results, with
raw values, are also written to export/results/NN.json for the warehouse.vvizh.com site (analysis/jsonout.py).
Run from the repo root after `dbt build`:

    uv run python analysis/run.py            # all
    uv run python analysis/run.py 04 07      # only the given numbers
"""

from __future__ import annotations

import datetime as dt
import decimal
import os
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))  # repo root, so analysis.jsonout can be imported

from analysis import jsonout  # noqa: E402
MAX_ROWS = 40


def fmt(value: object) -> str:
    """Format numbers English style (comma thousands separator, dot decimal)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int) or (isinstance(value, decimal.Decimal) and value == value.to_integral()):
        return f"{int(value):,}"
    if isinstance(value, (decimal.Decimal, float)):
        text = f"{float(value):,.2f}".rstrip("0").rstrip(".") if abs(float(value)) < 1000 else f"{float(value):,.1f}"
        return text
    if isinstance(value, dt.datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value).replace("|", "\\|")


def to_markdown(columns: list[str], rows: list[tuple]) -> str:
    lines = ["| " + " | ".join(columns) + " |", "|" + " --- |" * len(columns)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in rows[:MAX_ROWS]]
    if len(rows) > MAX_ROWS:
        lines.append(f"\n_{len(rows) - MAX_ROWS} more rows not shown._")
    return "\n".join(lines)


def split(sql: str) -> list[tuple[str, str]]:
    """Split a file into (title, query). A query ends at a code line (not a comment) that ends with `;`.
    Title = the first comment line belonging to that query."""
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
