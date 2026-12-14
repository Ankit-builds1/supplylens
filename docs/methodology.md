# Study design

## 1. How many observations are available?

The [manifest](../configs/repositories.csv) contains 50 repositories associated with npm packages and 50 associated with PyPI packages. Selection was manual and favored familiar libraries, frameworks and developer tools. Each repository contributes once, including monorepos. The labels describe an association with an ecosystem. They do not imply that the repository publishes a single package.

The analysis counts a 200 response with a nonempty checks array as usable. Across the six selected checks, the denominator is the number of usable assessments in each group. A value in [0, 10] is observed, an entry without an in-range number is unavailable and an omitted entry is absent. No value is imputed. The sensitivity window includes calendar ages 0 through 90 days on the retrieval date. Undated records stay in the primary sample only.

## 2. Which fields and relationships survive ingestion?

Syft reads a pinned Python requirements file and a JavaScript lockfile plus package manifest. The JavaScript root is an expected library. File components are excluded. For each library, count nonempty names, versions, package URLs, licenses and BOM references. An absent license field is a property of the inventory, not a licensing determination.

Compare both stages independently with the [expected graph](../fixtures/expected.json). Identity consists of ecosystem, unscoped name and exact version. Resolve BOM references before comparing directed edges. The query limits the projection to unscoped fixture names beginning with `sl-study-`. Preserved counts use set intersections. Duplicate counts compare row and unique counts. The Python requirements file declares no edges between its three entries.

## 3. Are the OSV records internally consistent?

Request ten fixed IDs independently of the inventory. Validate each returned document in memory against the pinned OSV JSON Schema. Check returned ID equality, optional summary and alias presence, and whether publication precedes or equals modification. Only derived fields are retained. An HTTP 404 means no document was returned for that request.

## 4. What happens when data is incomplete?

Create 100 copies of each of eleven completeness levels from 0% through 100% in 10-point steps. The resulting 1,100 rows have a known mean of 50%. Remove nested fractions of a seeded permutation or remove least-complete rows first. For each retained set, calculate its mean and its signed difference from 50 percentage points. Use 2,000 percentile bootstrap resamples of retained rows for a conditional 95% interval. Seed 2027 makes the experiment repeatable. Only one random deletion order is used.

Separately, traverse the [depth fixture](../fixtures/synthetic-graphs/depth.json) breadth-first. Count each reachable non-root node at its shortest distance. A shared child appears once. Divide the visible count by the known count at each level. The visibility mask is imposed by design.

## Reproducibility

The regression suite compares all eight regenerated CSVs with the checked-in tables at five decimal places. PDF metadata, SBOM timestamps, serial numbers and DuckDB storage bytes may differ between runs. The notebook queries the analytical tables directly.
