# ADR 0001: paths are not SQL or arbitrary export names

Status: accepted, operational release 0.2.

Decision: pass bronze source paths as DuckDB SQL parameters, not interpolated string literals. A perfectly ordinary apostrophe in an operator directory previously broke loading. Warehouse table names exported to filesystem must be ASCII identifier segments; reject others before writing outside the bundle, preserving current pointer on failure.

Download publication: unique private temporary files, fsync, verified optional source hash, atomic no-clobber hardlink, cleanup on errors. Concurrent winners must be inspected, never silently overwritten. Previous shared .partial path could be truncated by a second downloader and last-finisher rename could overwrite another final. Changed cleanup is deliberate: partial transfers are not retained/resumed. Local filesystem hardlink support required. No distributed or power-loss durability guarantee, and no whole-source-directory atomic commit exists.

Remaining scope: trusted same-host filesystem/operator, single publisher for Delta pointer, mutable environment/dependency ranges. Arbitrary identifier export is intentionally unsupported rather than escaped into filesystem paths. Bronze loading is atomic for its pair of tables, not atomic with downstream dbt/Delta; immutable bundle/current pointer is the separate publication boundary. Source-data rights, original month coverage and aggregate semantics remain documented separately.
