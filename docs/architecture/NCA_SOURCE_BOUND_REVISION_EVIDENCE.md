# Source-bound evidence for claim revision

Revision policies may receive source-bound evidence records. When source binding
is supplied, the record includes source ID, complete source text, SHA-256 of
exact UTF-8 source text, and a half-open Python string offset range. The excerpt
must equal the exact source slice.

The provenance graph receives only evidence ID, provenance root, and derivation
IDs. The injected policy receives the full validated evidence record, including
the excerpt. This separates semantic input from provenance grouping without
treating source metadata as proof of independence.

Records without source binding remain supported for provenance-only unit tests
and legacy callers. They are not evidence of source-grounded semantic revision.
Integrity and offsets do not establish truth, credibility, or independence.
