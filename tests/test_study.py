import json
from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError

from supplylens import analysis as a
from supplylens import collect, inventory

S = Path("data/samples")


@pytest.fixture(scope="module")
def tables():
    return a.analyze(S)


def test_snapshot_denominators(tables):
    t = tables["sample"]
    assert list(t.requested) == [50, 50]
    assert list(t.available) == [47, 47]
    assert (t.available + t.missing == t.requested).all()
    c = tables["checks"]
    assert (c.measured + c.absent + c.unavailable == 47).all()


def test_age_sensitivity(tables):
    p = tables["recent"].query("field=='Packaging'")
    assert list(p.measured + p.unavailable + p.absent) == [45, 47]


def test_osv_projection(tables):
    row = tables["osv"].iloc[0]
    assert row.requested == 10 and row.returned == row.valid == row.matching_id == 9
    for record in a.load(S / "published.json")["osv"]:
        assert not {"affected", "details", "references"} & set(record)


def test_zero_is_observed(monkeypatch):
    monkeypatch.setattr(
        collect,
        "fetch",
        lambda url: (
            {
                "checks": [
                    {"name": "zero", "score": 0},
                    {"name": "na", "score": -1},
                    {"name": "null"},
                ]
            },
            {"status": 200},
        ),
    )
    assert collect.score({"repository": "toy"})["checks"] == {
        "zero": True,
        "na": False,
        "null": False,
    }


def test_missing_not_false():
    rows = [
        a.Assessment(ecosystem=e, repository=e, status=200, checks={"one": False})
        for e in ("npm", "PyPI")
    ]
    _, x = a.coverage(rows, ["one", "two"])
    assert x.absent.tolist() == [0, 1, 0, 1]
    assert x.unavailable.tolist() == [1, 0, 1, 0]
    with pytest.raises(ValueError, match="Duplicate"):
        a.coverage(rows + rows, ["one"])


def test_strict_boolean():
    with pytest.raises(ValidationError):
        a.Assessment(ecosystem="npm", repository="toy", status=200, checks={"a": -1})


def test_graph_roundtrip(tables):
    df = tables["retention"]
    assert df.preserved.tolist() == [7, 3, 7, 3]
    assert df[["missing", "extra", "duplicates"]].to_numpy().sum() == 0


def test_directed_edges():
    result = a.retention([("a", "b")], [("b", "a"), ("b", "a")])
    assert result == {"expected": 1, "preserved": 0, "missing": 1, "extra": 1, "duplicates": 1}


def test_files_excluded(tables):
    t = tables["fields"].query("field=='licenses'")
    assert t.total.sum() == 7 and t.present.sum() == 2


def test_cyclic_shortest_path():
    df = a.depth(
        {"root": "a", "edges": [["a", "b"], ["b", "c"], ["a", "c"], ["c", "a"]], "observed": ["b"]}
    )
    assert df.percent.tolist() == [50]


def test_simulation(tables):
    df = tables["simulation"]
    assert (df.query("removed_pct==0")["mean"] == 50).all()
    assert df.iloc[-1].bias_pp == pytest.approx(27.272727)
    assert (df.low <= df.high).all()
    cfg = {"seed": 3, "bootstrap": 100, "rates": [0.1]}
    pd.testing.assert_frame_equal(a.simulate(cfg), a.simulate(cfg))


def test_invalid_rate():
    with pytest.raises(ValueError):
        a.simulate({"seed": 4, "rates": [1]})


def test_fail_on_incompatible_sbom(tmp_path):
    (tmp_path / "graph.json").write_text("{}")
    (tmp_path / "javascript.json").write_text(
        json.dumps({"bomFormat": "CycloneDX", "specVersion": "1.7"})
    )
    with pytest.raises(ValueError, match="1.5"):
        a.inventory(tmp_path)


def test_graphql_error(monkeypatch):
    class ErrorResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"errors": ["invalid query"]}

    monkeypatch.setattr(inventory.requests, "post", lambda *args, **kwargs: ErrorResponse())
    with pytest.raises(ValueError, match="invalid query"):
        inventory.query("http://localhost")


def test_csv_regression(tables):
    for k, frame in tables.items():
        assert (
            frame.to_csv(index=False, float_format="%.5f", lineterminator="\n")
            == Path(f"data/processed/{k}.csv").read_text()
        )
