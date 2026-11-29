# Local security scope

No multi-tenant or network service security is claimed. Keep dashboard loopback-only and protect local source/DB/Delta directories. Taxi data is public trip data but can still carry location privacy concerns; publish aggregate evidence, not personal identifiers or raw source data.

Bronze file paths use SQL parameters, export table names use a narrow filesystem-safe contract, downloads use private unique staging with no-clobber publication and optional independently reviewed source hash pins. These controls do not authenticate a publisher, establish data rights, sandbox hostile DuckDB/Parquet input, or protect a local directory an attacker can rewrite. Download size cap is 2 GB per file and timeout is per request/read, not a total wall-clock deadline. Interrupted staging is cleaned; no resume support.

CI has read-only repository permissions and action commit pins. Requirements remain ranges and the Python base tag is mutable: not hermetic or a clean vulnerability audit. Independent dependency/security review and deployment-specific access controls remain needed. Free tooling is not production certification.
