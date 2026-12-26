# Ledgerline Engineering Standards (synthetic demo project)

## Money
- Store all currency amounts as integer minor units in `amount_cents` (BIGINT).
- Never use float for money; API responses expose integer cents + ISO currency code.

## Migrations
- `ledger_entries.account_ref` is a legacy column still read by the external partner sync.
- Keep `account_ref` until the partner sync migration completes; review date 2027-02-15.
- Do not drop `account_ref` in Q4/Q1 migration windows.

## CSV export
- Endpoint: `GET /api/v2/entries/export.csv`, UTF-8, header row
  `entry_id,amount_cents,currency,created_at`.
- Keep `/api/v1` endpoints unchanged for legacy clients.
- Stream rows in batches of 2,000 with a server-side cursor; never build the full
  CSV in memory (see incident 2026-12-18: 80 MB export OOM'd the 512 MB worker).
- Before enabling feature flag `export_v2_csv`, benchmark 500,000 rows on staging
  and verify P95 latency < 2s.
