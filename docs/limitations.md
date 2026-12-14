# Interpretation and limitations

- The sample is small, intentionally balanced and nonrandom. Its coverage estimates apply only to the selected repositories. A larger study could stratify by size, ecosystem and activity before sampling.
- The earliest npm assessment predates the retrieval date by over four years. Restricting dates reduces this mismatch but cannot control for every change in tools or reporting.
- Two retrievals four minutes apart returned different numbers of usable assessments. See the [run log](../data/run-log.csv). A missing response does not establish that no assessment exists.
- Phase one measures check availability. The project does not measure inherited vulnerabilities, identify weak packages or estimate the security of an ecosystem.
- The two fixtures use fictional unscoped packages. The round trip does not test scoped identifiers, peer dependencies, version ranges or installation behavior.
- The OSV sample is a small schema smoke test. Records and validation results may change. Offline builds replay the stored validation outcomes.
- Neither simulation estimates real missingness. The depth graph is separate from the GUAC round trip. Its observation mask deliberately removes more information at greater depths.
- For publication, report aggregate counts, include denominators and describe unavailable observations. Avoid ranking maintainers.
