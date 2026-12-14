"""Fetch published metadata only. No package-to-advisory matching."""

import csv
import hashlib
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

import requests
import yaml
from jsonschema import Draft202012Validator, FormatChecker
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def fetch(url: str) -> tuple[dict, dict]:
    with requests.Session() as s:
        s.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=2,
                    backoff_factor=1,
                    status_forcelist=[429, 502, 503, 504],
                    raise_on_status=False,
                )
            ),
        )
        try:
            r = s.get(url, timeout=18)
            meta = {
                "url": url,
                "status": r.status_code,
                "sha256": hashlib.sha256(r.content).hexdigest(),
            }
            return (r.json() if r.ok else {}), meta
        except (requests.RequestException, ValueError) as exc:
            logging.getLogger(__name__).warning("%s: %s", url, type(exc).__name__)
            return {}, {"url": url, "status": 0}


def score(row: dict) -> dict:
    data, meta = fetch(
        "https://api.securityscorecards.dev/projects/github.com/" + row["repository"]
    )
    checks = data.get("checks", [])
    return {
        **row,
        **meta,
        "date": data.get("date"),
        "tool": data.get("scorecard", {}).get("version"),
        "checks": {
            x["name"]: isinstance(x.get("score"), (float, int)) and 0 <= x["score"] <= 10
            for x in checks
        },
    }


@lru_cache
def validator() -> Draft202012Validator:
    schema, meta = fetch(
        "https://raw.githubusercontent.com/ossf/osv-schema/77d270b2f023eaf96f202ff1a42706ffee1ae44c/validation/schema.json"
    )
    if meta.get("sha256") != "756cb44f7f5058adf8ec3156f335d9ef2576b0f0e5fb99c92bb04335e218e93c":
        raise ValueError("Unexpected OSV schema")
    return Draft202012Validator(schema, format_checker=FormatChecker())


def osv(key: str) -> dict:
    data, meta = fetch("https://api.osv.dev/v1/vulns/" + key)
    return {
        **meta,
        "schema_valid": validator().is_valid(data) if data else None,
        "id": data.get("id"),
        "modified": data.get("modified"),
        "published": data.get("published"),
        "aliases_present": bool(data.get("aliases")),
        "summary_present": bool(data.get("summary")),
    }


def main() -> None:
    cfg = yaml.safe_load(Path("configs/study.yaml").read_text())
    with Path("configs/repositories.csv").open() as f:
        sample = list(csv.DictReader(f))
    validator()
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(score, sample))
        records = list(pool.map(osv, cfg["advisories"]))
    for group in [rows, records]:
        if not any(r["status"] == 200 for r in group):
            raise RuntimeError("No successful responses. Snapshot unchanged.")
    dest = Path(".local/refresh")
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "published.json").write_text(
        json.dumps(
            {
                "retrieved": datetime.now(UTC).isoformat(),
                "scorecard": rows,
                "osv": records,
            },
            indent=2,
        )
        + "\n"
    )
    print([(len(g), sum(r["status"] == 200 for r in g)) for g in [rows, records]])


if __name__ == "__main__":
    main()
