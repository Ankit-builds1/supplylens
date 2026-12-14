# Source register

The frozen study uses the first row group in [run-log.csv](run-log.csv). A later run is preserved as aggregate counts only.

- [Scorecard](https://github.com/ossf/scorecard) supplied existing assessments via the [public API](https://api.securityscorecards.dev/). Source URLs, response hashes, assessment dates, tool versions and numeric availability flags are in [published.json](samples/published.json). Scores and per-check messages are discarded.
- [OSV](https://google.github.io/osv.dev/api/) supplied records by fixed ID. The [validation schema](https://github.com/ossf/osv-schema/blob/77d270b2f023eaf96f202ff1a42706ffee1ae44c/validation/schema.json) is pinned by commit and SHA-256. Only a projection is saved. Hashes refer to response bodies before projection. Status 0 denotes a transport or decoding failure.
- [Syft](https://oss.anchore.com/docs/guides/sbom/formats/) generated the Python and JavaScript files in samples from fictional manifests. [GUAC](https://docs.guac.sh/guac/guac-graphql/) provided the graph projection. The original tool versions are documented in the project README.

| Table | Unit |
|---|---|
| sample | Repository counts and date bounds by group |
| checks, recent | Numeric availability, unavailable values and absent fields by check and group |
| osv | Record and validation counts |
| fields | Nonempty metadata fields per fixture |
| retention | Expected, preserved, missing, additional and duplicate elements per stage |
| depth | Visibility at each shortest distance in the synthetic graph |
| simulation | Retained mean, interval and bias by removal rate and mechanism |

Published metadata remains subject to upstream terms. The synthetic fixtures contain no installed packages.
