# Invoice Notes Auto-Population Agent

A Claude-powered agent that automatically populates required invoice note fields for Flexport's top GR clients before invoice sharing.

## Problem (Project Umbra finding 2.2)

Operators must manually copy-paste structured data (shipment names, ports, rates, chassis days, FX rates, etc.) into the invoice notes section before sharing invoices. This is a blocker for autoshare across 6 major clients and costs significant operator time every week.

## What it does

1. **Loads manifest** — reads all pending shipments and each client's required note fields
2. **Batch-populates notes** — fills the correct template for every shipment automatically
3. **Exports CSV** — produces a review-ready spreadsheet of all generated notes

## Clients supported

| Client | Required Fields | Mode |
|---|---|---|
| Cisco | Shipment name, lane, service level, ACAS fee, in-bond fee, origin screening rate | Air |
| Meraki | FlexID, service level, carrier, partner tag, GRI bundled, route | Ocean |
| Climax Molybdenum | FlexID, gate-in date, container rate, chassis days, THS charge, lane ID | Ocean |
| Extreme Networks | Shipment name, service level, carrier tag, partner tag, delivery ID, dest province | Air |
| Rhode Skin | Shipment name, BOL number, dest port, storage free days, storage/leakage charges | Air |
| Bosch | FlexID, delivery ID, entity, cartage rate, FX rate + currency + pickup date | Ocean |

## Requirements

```
pip install anthropic
```

AWS credentials with Bedrock access, or set `ANTHROPIC_API_KEY`.

## Usage

```bash
# Generate mock data + run agent
python3 run.py

# Generate mock data only
python3 run.py --mock

# Run agent only (data must exist)
python3 run.py --agent
```

## Output

- `output/populated_notes.json` — all generated notes with metadata
- `output/invoice_notes_export.csv` — operator review CSV

## Project structure

```
agent.py      — Claude tool-use agent loop
tools.py      — load_manifest, lookup_shipment_data, generate_invoice_note, populate_invoice_notes, export_results
mock_data.py  — generates 18 fake shipments across 6 clients
run.py        — entry point
```
