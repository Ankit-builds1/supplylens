# Data flow

```mermaid
flowchart LR
  A[Scorecard API] --> B[Availability flags]
  C[OSV records] --> D[JSON Schema validation]
  F[Fictional manifests] --> S[Syft CycloneDX 1.5]
  S --> G[GUAC memory graph]
  G --> Q[GraphQL projection]
  B --> P[Python analysis]
  D --> P
  S --> P
  Q --> P
  T[Synthetic controls] --> P
  P --> R[CSV and DuckDB]
  P --> V[PDF and figures]
```

The three input streams answer different questions. They share a reporting layer. No package identities connect the OSV and repository samples.

| Module | Responsibility |
|---|---|
| [collect](../src/supplylens/collect.py) | Request existing records with timeouts, bounded retries and four workers. Retain the response hash and metadata projection. |
| [inventory](../src/supplylens/inventory.py) | Run the two local exports, ingest both, then extract names, versions and edges from the fixture graph. |
| [analysis](../src/supplylens/analysis.py) | Validate manifests, calculate proportions, compare sets and run the controlled experiments. |
| [report](../src/supplylens/report.py) | Render the same tables into six figures and three report pages. |
| [cli](../src/supplylens/cli.py) | Choose cached or fresh inputs and persist the outputs. |

## Troubleshooting

If the server cannot start, check that port 18473 is available. If collection fails, check the executable versions and schema digest before changing the pinned input. Run the frozen build for an offline demonstration. If a public service returns no usable records for an entire group, the main comparison stops. Missing recent data appears as a zero denominator. Close notebook database connections before regenerating in place.
