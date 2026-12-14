# SupplyLens

[![Offline study](https://github.com/Ankit-builds1/supplylens/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Ankit-builds1/supplylens/actions/workflows/ci.yml)
[![Publish dashboard](https://github.com/Ankit-builds1/supplylens/actions/workflows/pages.yml/badge.svg?branch=main)](https://github.com/Ankit-builds1/supplylens/actions/workflows/pages.yml)

**How much evidence is available for a fair comparison of open source projects?** SupplyLens measures gaps in software supply chain metadata and shows how missing observations can change a research result.

[**Explore the dashboard**](https://ankit-builds1.github.io/supplylens/) · [Read the PDF](reports/SupplyLens.pdf) · [Browse the data](data/processed/) · [Open the notebook](notebooks/exploration.ipynb) · [Reproduce the study](#reproduce-the-study)

## Same retrieval rate, different coverage

On 14 December 2026, OpenSSF Scorecard returned usable assessments for **47 of 50 repositories in each group**. Looking only at that retrieval rate would hide a difference in the evidence available for individual checks.

| Measurement | npm sample | PyPI sample |
|---|---:|---:|
| [Assessments retrieved](data/processed/sample.csv) | 47/50 (94%) | 47/50 (94%) |
| [Assessments with a numeric Packaging result](data/processed/checks.csv) | 13/47 (27.7%) | 26/47 (55.3%) |
| [Same check, assessments at most 90 days old](data/processed/recent.csv) | 13/45 (28.9%) | 26/47 (55.3%) |

The 90-day filter removed two npm assessments. Neither had a numeric Packaging result, so the percentage rose even though the number of observations stayed at 13. **Report the numerator and denominator together** when comparing checks across ecosystems.

![Coverage of six Scorecard checks. Packaging has the largest gap between the two samples.](reports/figures/checks.png)

A score of zero counts as measured. A check with no usable value stays unknown. The [100 repositories](configs/repositories.csv) were selected by hand and favor established projects. These results describe metadata availability in this sample. They cannot establish which ecosystem is safer.

## Reproduce the study

Use Git, Python 3.12 and [uv](https://docs.astral.sh/uv/). Run the commands below from a new checkout. After installation, the saved-data analysis runs offline without Syft or a GUAC server.

```sh
git clone https://github.com/Ankit-builds1/supplylens.git
cd supplylens
uv sync --locked
uv run --frozen pytest -q
uv run --frozen supplylens build --out build
```

Open **`build/reports/SupplyLens.pdf`**. The build also creates six figures in `build/reports/figures/` and eight CSVs plus `study.duckdb` in `build/data/processed/`. The [regression tests](tests/test_study.py) compare the computed tables with the published CSVs at five decimal places.

<details>
<summary><strong>Query the result in DuckDB</strong></summary>

Save this example as `inspect_study.py` in the repository root and run `uv run --frozen python inspect_study.py`.

```python
import duckdb

with duckdb.connect("build/data/processed/study.duckdb", read_only=True) as db:
    results = db.sql("""
        SELECT ecosystem, measured,
               measured + unavailable + absent AS assessments,
               round(percent, 1) AS coverage_pct
        FROM checks
        WHERE field = 'Packaging'
        ORDER BY lower(ecosystem)
    """).fetchall()
    for row in results:
        print(row)
```

The query should return 13 of 47 for npm and 26 of 47 for PyPI. Change `FROM checks` to `FROM recent` to reproduce the age filter.

The [notebook](notebooks/exploration.ipynb) expects `data/processed/study.duckdb` at the repository root. To use that path, run `uv run --frozen supplylens build` without `--out`. This also regenerates the tracked tables and report in place. Open the notebook in a Python 3.12 Jupyter kernel with the project dependencies.

</details>

<details>
<summary><strong>Build with Docker Compose</strong></summary>

From the repository root, run `docker compose run --rm --build report`. Building the image requires network access. The [report container](compose.yaml) runs offline and writes to `.local/docker/`. Open `.local/docker/reports/SupplyLens.pdf`.

</details>

## How the pipeline works

SupplyLens keeps three sources of evidence separate. The public records describe real observations, the fictional packages have known identities and relationships, and the simulations have known starting values.

```mermaid
flowchart TD
    A[Published Scorecard assessments] --> B[Check availability and age]
    C[Fixed OSV record IDs] --> D[Schema and date validation]
    E[Two fictional manifests] --> F[Syft · CycloneDX 1.5]
    F --> G[GUAC · GraphQL]
    F --> H[Compare with expected inventory]
    G --> H
    B --> I[Python analysis]
    D --> I
    H --> I
    J[Controlled missingness and depth] --> I
    I --> K[DuckDB and CSV tables]
    I --> L[Figures and PDF]
    K --> M[Published dashboard]
    L --> M
    G --> M
```

| Question | Evidence | Result |
|---|---|---|
| Which fields appear in the software bills of materials? | [Syft field counts](data/processed/fields.csv) | All seven library components had names, versions and package URLs. Two carried license metadata. |
| Did the inventory survive ingestion? | [GUAC projection](data/samples/graph.json) and [expected graph](fixtures/expected.json) | Both stages preserved all seven identities and three directed edges, with no unexpected or duplicate entries. |
| Were the published advisory records internally consistent? | [OSV validation](data/processed/osv.csv) | Nine of ten IDs returned records. All nine passed schema validation, matched the requested ID and had consistent dates. |
| How are shared dependencies counted? | [Synthetic depth experiment](data/processed/depth.csv) | Each reachable node counts once at its shortest distance from the root. The visibility mask is deliberate. |

The OSV sample is independent of the inventories. SupplyLens does not match advisories to packages or estimate inherited vulnerability risk. See the [methodology](docs/methodology.md), [source register](data/README.md) and [limitations](docs/limitations.md) for the study boundaries.

## What happens when records disappear?

[Open the simulator](https://ankit-builds1.github.io/supplylens/#simulator) and choose **50%**. Both experiments start with the same 1,100 synthetic rows, each representing ten possible metadata fields. The true mean completeness is 50%.

| Removal rule | Rows left | Observed mean | 95% bootstrap interval |
|---|---:|---:|---:|
| Random order | 550 | 49.5% | 46.9%–52.3% |
| Least complete first | 550 | 77.3% | 75.9%–78.6% |

![The random sample stays close to 50% as rows disappear. Selective removal raises the observed mean to 77.3%.](reports/figures/sensitivity.png)

The second interval is narrower, yet it excludes the known mean by a wide margin. Resampling the retained rows cannot recover the observations that were systematically removed. The [experiment](data/processed/simulation.csv) uses one seeded deletion order and 2,000 bootstrap resamples per condition.

## Run a fresh collection

The frozen snapshot makes comparisons repeatable. A [second collection](data/run-log.csv) a few minutes later returned 92 usable Scorecard assessments instead of 94. Save each run before refreshing if you want to study changes over time.

Run `uv run --frozen supplylens <command>` from the repository root.

| Command | Inputs and services | Default output |
|---|---|---|
| `build` | Committed snapshot and fixtures | `data/processed/` and `reports/` |
| `collect` | Public Scorecard and OSV records, pinned OSV schema | `.local/refresh/published.json` |
| `inventory` | Syft, GUAC and two fictional manifests | `.local/inventory/` |
| `live` | Fresh collection, inventory and analysis | `.local/live/` for the report and tables |

For `inventory` and `live`, install [Syft 1.57.2](https://github.com/anchore/syft/releases/tag/v1.57.2) and [GUAC 1.1.0](https://github.com/guacsec/guac/releases/tag/v1.1.0). Verify the release checksums. Put `syft`, `guacone` and `guacgql` on your PATH or set `SYFT`, `GUACONE` and `GUACGQL` to their executable paths. Use an isolated development environment with port `18473` free for the temporary in-memory server.

> [!IMPORTANT]
> The package names in [fixtures](fixtures/) are fictional. Do not install them. Syft reads the manifests directly.

```sh
uv run --frozen supplylens live
```

**Why pin CycloneDX 1.5?** In the Windows trial, GUAC 1.1.0 rejected both default CycloneDX 1.7 documents even though the collector exited successfully. With 1.5, GUAC accepted both. The [inventory runner](src/supplylens/inventory.py) checks the ingestion receipt, then queries the graph. The [retention table](data/processed/retention.csv) compares actual identities and directed edges against the fixture so equal counts cannot hide a substitution.

## Contribute

| To change | Start here |
|---|---|
| Sample, checks, seed or deletion rates | [Repository manifest](configs/repositories.csv) and [study configuration](configs/study.yaml) |
| Record collection or schema validation | [Collector](src/supplylens/collect.py) and [source register](data/README.md) |
| Graph projection | [GraphQL query](configs/inventory.graphql) and [inventory runner](src/supplylens/inventory.py) |
| Statistics, charts or report text | [Analysis](src/supplylens/analysis.py) and [report generator](src/supplylens/report.py) |
| Interactive views | [React dashboard](web/main.tsx) and [download export](web/export.mjs) |

Before opening a pull request, run the checks below. For changes to a measure, include a small example with an expected result and explain any change in the denominator. Keep the snapshot and manifests consistent.

```sh
uv run --frozen ruff check src tests
uv run --frozen ruff format --check src tests
uv run --frozen pytest -q
```

The [study workflow](.github/workflows/ci.yml) runs on pushes and pull requests and uploads the generated report. The [Pages workflow](.github/workflows/pages.yml) publishes the committed results on pushes to `main`. A local `live` run leaves the published dashboard unchanged.

<details>
<summary><strong>Preview the dashboard locally</strong></summary>

Use Node.js 24. The production preview includes the PDF and CSV downloads.

```sh
cd web
npm ci
npm run build
npx vite preview
```

Open the printed URL under `/supplylens/`. After a data refresh, check the snapshot date, written findings, graph positions and downloads against the updated tables.

</details>

---

An independent study by [Ankit Dash](https://github.com/Ankit-builds1). The [MIT license](LICENSE) covers the original code. Upstream records retain their source terms. SupplyLens is independent of OpenSSF and the Linux Foundation.
