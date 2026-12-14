"""Descriptive measures. A check's availability never encodes its score."""

import json
from collections import defaultdict, deque
from datetime import date as DateType
from datetime import datetime
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
import yaml
from pydantic import BaseModel, Field, StrictBool
from scipy.stats import bootstrap


class Assessment(BaseModel):
    ecosystem: Literal["npm", "PyPI"]
    repository: str
    status: int
    checks: dict[str, StrictBool]
    date: DateType | datetime | None = None


class Advisory(BaseModel):
    status: int
    url: str
    id: str | None
    schema_valid: StrictBool | None
    published: datetime | None
    modified: datetime | None
    summary_present: StrictBool
    aliases_present: StrictBool


class Snapshot(BaseModel):
    retrieved: datetime
    scorecard: list[Assessment] = Field(min_length=1)
    osv: list[Advisory] = Field(min_length=1)


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf8"))


def coverage(
    rows: list[Assessment], checks: list[str], allow_empty: bool = False
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if len({r.repository.lower() for r in rows}) != len(rows):
        raise ValueError("Duplicate repository")
    counts = []
    fields = []
    for eco in ["npm", "PyPI"]:
        group = [r for r in rows if r.ecosystem == eco]
        valid = [r for r in group if r.status == 200 and r.checks]
        if not valid and not allow_empty:
            raise ValueError(f"No usable records for {eco}")
        dates = [r.date.date() if isinstance(r.date, datetime) else r.date for r in valid if r.date]
        counts.append(
            {
                "ecosystem": eco,
                "requested": len(group),
                "available": len(valid),
                "missing": len(group) - len(valid),
                "dated": len(dates),
                "earliest": min(dates, default=None),
                "latest": max(dates, default=None),
            }
        )
        for check in checks:
            present = sum(check in r.checks for r in valid)
            measured = sum(r.checks.get(check, False) for r in valid)
            fields.append(
                {
                    "ecosystem": eco,
                    "field": check,
                    "measured": measured,
                    "unavailable": present - measured,
                    "absent": len(valid) - present,
                    "percent": 100 * measured / len(valid) if valid else np.nan,
                }
            )
    return pd.DataFrame(counts), pd.DataFrame(fields)


def advisory_summary(records: list[Advisory]) -> pd.DataFrame:
    good = [r for r in records if r.status == 200]
    if not good:
        raise ValueError("No OSV responses")
    return pd.DataFrame(
        [
            {
                "requested": len(records),
                "returned": len(good),
                "valid": sum(r.schema_valid is True for r in good),
                "matching_id": sum(r.id == r.url.split("/")[-1] for r in good),
                "summary": sum(r.summary_present for r in good),
                "aliases": sum(r.aliases_present for r in good),
                "chronological": sum(
                    bool(r.published and r.modified and r.published <= r.modified) for r in good
                ),
            }
        ]
    )


def retention(expected: list, actual: list) -> dict:
    ref = set(expected)
    observed = set(actual)
    return {
        "expected": len(ref),
        "preserved": len(ref & observed),
        "missing": len(ref - observed),
        "extra": len(observed - ref),
        "duplicates": len(actual) - len(observed),
    }


def inventory(folder: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    truth = load(Path("fixtures/expected.json"))
    graph = load(folder / "graph.json")
    fields = []
    packages = []
    edges = []
    for sample in ["javascript", "python"]:
        doc = load(folder / (sample + ".json"))
        if doc.get("bomFormat") != "CycloneDX" or doc.get("specVersion") != "1.5":
            raise ValueError("Expected CycloneDX 1.5")
        libs = [c for c in doc["components"] if c["type"] == "library"]
        if not libs:
            raise ValueError("Empty package inventory")
        refs = {c["bom-ref"]: c.get("purl") for c in libs if c.get("bom-ref")}
        packages.extend(c["purl"] for c in libs if c.get("purl"))
        for item in doc.get("dependencies", []):
            for child in item.get("dependsOn", []):
                if refs.get(item["ref"]) and refs.get(child):
                    edges.append((refs[item["ref"]], refs[child]))
        for f in ["name", "version", "purl", "licenses", "bom-ref"]:
            count = sum(bool(c.get(f)) for c in libs)
            fields.append(
                {
                    "fixture": sample,
                    "field": f,
                    "present": count,
                    "total": len(libs),
                    "percent": count * 100 / len(libs),
                }
            )
    rows = []
    for stage, nodes, links in [
        ("Syft", packages, edges),
        ("GUAC", graph["packages"], graph["edges"]),
    ]:
        for kind, items in [("packages", nodes), ("edges", list(map(tuple, links)))]:
            expected = truth[kind] if kind == "packages" else list(map(tuple, truth[kind]))
            rows.append(dict(stage=stage, kind=kind, **retention(expected, items)))
    return pd.DataFrame(fields), pd.DataFrame(rows)


def depth(graph: dict) -> pd.DataFrame:
    children = defaultdict(list)
    for a, b in graph["edges"]:
        children[a].append(b)
    dist = {graph["root"]: 0}
    queue = deque(dist)
    while queue:
        a = queue.popleft()
        for b in children[a]:
            if b not in dist:
                dist[b] = dist[a] + 1
                queue.append(b)
    rows = []
    for level in sorted(set(dist.values()) - {0}):
        nodes = {k for k, v in dist.items() if v == level}
        found = len(nodes.intersection(graph["observed"]))
        rows.append(
            {
                "depth": level,
                "observed": found,
                "total": len(nodes),
                "percent": 100 * found / len(nodes),
            }
        )
    return pd.DataFrame(rows)


def simulate(cfg: dict) -> pd.DataFrame:
    # Each synthetic row has ten metadata fields. Known completeness spans 0 to 100%.
    population = np.tile(np.arange(11, dtype=float) * 10, 100)
    rng = np.random.default_rng(cfg["seed"])
    orders = {
        "Random": rng.permutation(len(population)),
        "Least complete first": np.argsort(population),
    }
    rows = []
    for mode, order in orders.items():
        for rate in cfg["rates"]:
            if not 0 <= rate < 1:
                raise ValueError("Invalid removal rate")
            kept = population[order[round(rate * len(order)) :]]
            ci = bootstrap(
                (kept,),
                np.mean,
                method="percentile",
                n_resamples=cfg["bootstrap"],
                batch=100,
                rng=np.random.default_rng(cfg["seed"]),
            ).confidence_interval
            rows.append(
                {
                    "mode": mode,
                    "removed_pct": 100 * rate,
                    "n": len(kept),
                    "mean": kept.mean(),
                    "low": ci.low,
                    "high": ci.high,
                    "bias_pp": kept.mean() - population.mean(),
                }
            )
    return pd.DataFrame(rows)


def analyze(folder: Path) -> dict[str, pd.DataFrame]:
    cfg = yaml.safe_load(Path("configs/study.yaml").read_text())
    snap = Snapshot.model_validate(load(folder / "published.json"))
    manifest = pd.read_csv("configs/repositories.csv")
    if list(zip(manifest.ecosystem, manifest.repository)) != [
        (r.ecosystem, r.repository) for r in snap.scorecard
    ]:
        raise ValueError("Snapshot and repository manifest disagree")
    if [r.url.split("/")[-1] for r in snap.osv] != cfg["advisories"]:
        raise ValueError("OSV manifest mismatch")
    sample, checks = coverage(snap.scorecard, cfg["checks"])
    fields, graph = inventory(folder)
    recent = []
    for row in snap.scorecard:
        stamp = row.date.date() if isinstance(row.date, datetime) else row.date
        if stamp and 0 <= (snap.retrieved.date() - stamp).days <= 90:
            recent.append(row)
    _, fresh = coverage(recent, cfg["checks"], allow_empty=True)
    return {
        "sample": sample,
        "checks": checks,
        "recent": fresh,
        "osv": advisory_summary(snap.osv),
        "fields": fields,
        "retention": graph,
        "depth": depth(load(Path("fixtures/synthetic-graphs/depth.json"))),
        "simulation": simulate(cfg),
    }
