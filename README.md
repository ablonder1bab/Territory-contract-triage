# Territory Contract Triage

## The Plan

This app helps service sales reps on my team — like Cindy Smith — triage a territory of lab-instrument service contracts; Kerry Hilton, a colleague outside the course, will be the person who tries it. The rep picks a stage — Expiring Soon, Lapsed, or New Business — and sees a ranked list of accounts in that stage, each with its contact, instrument, and deal-readiness notes. The real data lives in Instrument_Catalog: actual Leica Biosystems instrument and product-line names, verified against Leica's public catalog before writing this plan — everything customer- and contract-specific is synthetic, built only to mirror a real service-contract report's shape. The ranked list is answered by joining Contracts (coverage, dates, notes) with Instruments and Customers on InstrumentID and CustomerID. When the rep selects an account, an AI step reads its notes and drafts a ready-to-send outreach email.

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
