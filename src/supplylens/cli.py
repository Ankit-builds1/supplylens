"""Run from the repository root."""

import argparse
import logging
from pathlib import Path

import duckdb

from . import analysis, collect, inventory


def build(folder: Path, out: Path) -> None:
    from .report import render

    tables = analysis.analyze(folder)
    processed = out / "data/processed"
    processed.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(processed / "study.duckdb")) as db:
        for name, frame in tables.items():
            frame.to_csv(
                processed / (name + ".csv"), index=False, float_format="%.5f", lineterminator="\n"
            )
            db.register("source_frame", frame)
            db.execute(f'CREATE OR REPLACE TABLE "{name}" AS SELECT * FROM source_frame')
    render(tables, out / "reports", analysis.load(folder / "published.json")["retrieved"][:10])
    logging.getLogger(__name__).info("Built %d tables and report under %s", len(tables), out)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "collect", "inventory", "live"])
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    if args.command in ["collect", "live"]:
        collect.main()
    if args.command in ["inventory", "live"]:
        inventory.run()
    if args.command == "live":
        path = Path(".local/inventory")
        (path / "published.json").write_bytes(Path(".local/refresh/published.json").read_bytes())
        build(path, args.out or Path(".local/live"))
    if args.command == "build":
        build(Path("data/samples"), args.out or Path("."))


if __name__ == "__main__":
    main()
