# RPT-41 — CSV download for report rows

Requested by: Finance operations (Dana K.), 2026-12-02
Approved by: Reports team lead, 2026-12-03

Finance needs to download report rows into their spreadsheet tool.

## Change

Add a `format=csv` option to `GET /reports/<report_id>/rows`.

## Acceptance

1. `format=csv` returns `text/csv` with a header row.
2. CSV rows contain the same rows, in the same order, as the JSON response for the same request.
3. JSON stays the default when `format` is omitted.
4. Permission checks are unchanged.
