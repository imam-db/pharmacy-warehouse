"""Write a DuckDB file that holds only the marts schema: the artefact a downstream reader needs.

The full warehouse file also carries `raw`, staging and intermediate tables and is several times larger.
This copies every table of `marts` into a new file, in name order, and prints its size and SHA-256:

    uv run python scripts/export_marts.py [--source data/pharmacy.duckdb] [--out data/pharmacy-marts.duckdb]

The source is opened read-only. The output is replaced if it exists. Row order inside each table follows
the source, so the same warehouse gives the same rows; the file's bytes are not promised to be identical
between runs or DuckDB versions, which is why the checksum is printed and published next to the file.
"""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "marts"


def export_marts(source: Path, out: Path) -> dict[str, int]:
    """Copy the marts tables from `source` into a new file at `out`. Returns the row count of each table."""
    if not source.is_file():
        raise FileNotFoundError(f"warehouse file not found: {source}")
    if out.resolve() == source.resolve():
        raise ValueError("the output must not be the source file")
    if out.stem.lower() in (SCHEMA, "src"):
        # DuckDB names the catalog after the file; `marts.x` would then be ambiguous for every reader.
        raise ValueError(f"the output file must not be named {out.stem!r}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)

    counts: dict[str, int] = {}
    con = duckdb.connect(str(out))
    try:
        con.execute(f"attach '{source.as_posix()}' as src (read_only)")
        tables = [
            name
            for (name,) in con.execute(
                "select table_name from information_schema.tables "
                "where table_catalog = 'src' and table_schema = ? and table_type = 'BASE TABLE' order by 1",
                [SCHEMA],
            ).fetchall()
        ]
        if not tables:
            raise ValueError(f"no tables in schema {SCHEMA!r} of {source}")
        con.execute(f"create schema {SCHEMA}")
        for name in tables:
            con.execute(f'create table {SCHEMA}."{name}" as select * from src.{SCHEMA}."{name}"')
            counts[name] = con.execute(f'select count(*) from {SCHEMA}."{name}"').fetchone()[0]
        con.execute("detach src")
        con.execute("checkpoint")
    finally:
        con.close()
    return counts


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    default_source = Path(os.environ.get("PHARMACY_DUCKDB_PATH") or ROOT / "data" / "pharmacy.duckdb")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, default=default_source)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "pharmacy-marts.duckdb")
    args = parser.parse_args(argv)

    counts = export_marts(args.source, args.out)
    for name, rows in counts.items():
        print(f"{name:<32}{rows:>12,}")
    print(f"\n{args.out}  {args.out.stat().st_size / 1e6:.1f} MB  duckdb {duckdb.__version__}")
    print(f"sha256  {sha256(args.out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
