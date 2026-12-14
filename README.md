# SupplyLens

[**Explore the interactive dashboard**](https://ankit-builds1.github.io/supplylens/)

**How much data survives a software supply chain study?** This Python project measures coverage in published OpenSSF Scorecard records, checks a Syft → GUAC inventory round trip and validates a separate sample of OSV records. A controlled experiment shows what happens when the least complete observations disappear.

[Read the three-page report](reports/SupplyLens.pdf) · [Inspect the tables](data/processed) · [Review the methods](docs/methodology.md) · [Run the notebook](notebooks/exploration.ipynb)

## One result worth checking

On 14 December 2026, the Scorecard API returned records for **47 of 50 repositories in each group**. Yet the Packaging check had a numeric result for only 13 of 47 npm records and 26 of 47 PyPI records. Restricting the sample to the preceding 90 days changed the denominators to 45 and 47. The difference in availability persisted.

![Heatmap of the six check availability rates in the fixed sample](reports/figures/checks.png)

A zero counts as measured. A missing check stays unknown. These numbers measure coverage, not the quality of a maintainer's work. The groups are hand-picked, so these proportions cannot be generalized to either ecosystem.

| Evidence | Observation | Reproduce |
|---|---|---|
| Published Scorecard API | 94 usable records across 100 requests | [Sample](data/processed/sample.csv) |
| Syft 1.57.2 | 7 fixture libraries, 2 with license fields | [Fields](data/processed/fields.csv) |
| GUAC 1.1.0 via GraphQL | 7/7 identities and 3/3 directed edges preserved | [Round trip](data/processed/retention.csv) |
| OSV API | 9 of 10 fixed IDs returned records. All nine passed the pinned schema check. | [Validation](data/processed/osv.csv) |
| Simulated missingness | Removing the least complete half moved the mean from 50% to 77.3% | [Experiment](data/processed/simulation.csv) |

## Reproduce the saved study

Run from the repository root with Python 3.12 and [uv](https://docs.astral.sh/uv/). The first install downloads locked dependencies. The tests and saved-data build run without external services.

```sh
uv sync --locked
uv run --frozen pytest -q
uv run --frozen supplylens build --out build
```

Open `build/reports/SupplyLens.pdf`. The build also writes six PNGs, eight CSVs and a DuckDB database. Omit `--out build` to regenerate the repository outputs and create the database used by the notebook. The notebook runs in a Python 3.12 Jupyter kernel with these project dependencies.

With Docker Desktop or Docker Engine and Compose, run `docker compose run --rm --build report`. The image build needs network access. The container runs without a network and writes results to `.local/docker/`.

## Run a fresh study

The live path needs [Syft 1.57.2](https://github.com/anchore/syft/releases/tag/v1.57.2) and [GUAC 1.1.0](https://github.com/guacsec/guac/releases/tag/v1.1.0). Verify the upstream checksums. Put `syft`, `guacone` and `guacgql` on PATH or set the environment variables `SYFT`, `GUACONE` and `GUACGQL` to their executable paths.

```sh
uv run --frozen supplylens live
```

- `collect` alone reads the public snapshots into `.local/refresh/`. No API key is needed.
- `inventory` alone reads the fictional manifests, starts a short-lived in-memory GUAC service on port 18473, ingests both SBOMs and runs [this query](configs/inventory.graphql). Use an isolated development environment with the port free. The service exits after the query.
- `live` runs both and writes a separate report under `.local/live/`. Each run replaces the previous local results. Keep a copy before comparing runs. The committed sample is unchanged.
- Do **not** install the dependencies in `fixtures/`. The names are invented for this experiment. Syft reads the manifests directly.

**Compatibility finding.** GUAC 1.1.0 classified both default Syft CycloneDX 1.7 documents as unknown in the initial Windows run. Exporting CycloneDX 1.5 worked for both. The runner checks the ingestion receipt because the collector returned a successful process status even when it rejected the documents.

## What the experiment shows

![Random deletion leaves the mean near 50 percent while selective deletion raises it](reports/figures/sensitivity.png)

With half the synthetic records missing, random deletion left a mean of 49.5%. Selective deletion left 77.3%. A narrow interval around the second estimate would still miss the original mean. Report who is missing alongside any comparison.

## Development

```sh
uv run --frozen ruff check src tests
uv run --frozen ruff format --check src tests
uv run --frozen pytest -q
```

[GitHub Actions](.github/workflows/ci.yml) checks the frozen study and uploads the generated report. [Architecture](docs/architecture.md) explains the pipeline. [Limitations](docs/limitations.md) describes the sample, timing and scope. See [data provenance](data/README.md) for upstream sources and interpretation.

Independent portfolio study by Ankit Dash. No OpenSSF or Linux Foundation endorsement is implied. The [MIT license](LICENSE) covers original code. Upstream records remain subject to their original terms.

## Dashboard development

From the web directory, run `npm ci` and `npm run build` with Node.js 24. Use `npx vite preview` to test the site under `/supplylens/`, including downloads. The Pages workflow publishes the saved CSVs, GUAC projection and PDF on pushes to main. The simulator loads Plotly only when opened. After updating the study, review the dashboard narrative and graph positions before publishing.
