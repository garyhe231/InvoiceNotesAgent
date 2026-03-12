# Invoice Notes Auto-Population Agent

A Claude AI agent that automatically generates client-specific invoice notes for all shipments in a batch, replacing a manual lookup-and-type process across six different client formats.

Part of the [Project Umbra](https://github.com/garyhe231/UmbraDashboard) freight automation suite.

---

## The Problem

Six clients require invoice notes in client-specific formats with specific fields before invoices can be shared. Operators manually look up the required fields for each shipment and type the note. With dozens of shipments per week across six clients, this is a significant source of manual work and inconsistency — and it blocks invoice autoshare.

---

## What It Does

Five tools run in sequence:

| Step | Tool | Output |
|---|---|---|
| 1 | `load_manifest` | Shipment list and per-client note configs (required fields + template) |
| 2 | `lookup_shipment_data` | All structured fields for a single shipment, filtered to what that client needs |
| 3 | `generate_invoice_note` | Fills the client's note template with the shipment's field values |
| 4 | `populate_invoice_notes` | Batch: generates notes for all shipments, saves `output/populated_notes.json` |
| 5 | `export_results` | Writes `output/invoice_notes_export.csv` for operator review |

---

## Supported Clients

Each client has a configured set of `required_fields` and a `note_template`. The agent fills the template with shipment data:

| Client | Key fields in note |
|---|---|
| Cisco | Shipment name, lane, service level, ACAS fee, in-bond fee, origin screening rate |
| Meraki | Flex ID, service level, carrier, partner tag, GRI bundled, route |
| Climax | Flex ID, gate-in date, container rate, chassis days, THS charge, lane ID |
| Extreme Networks | Shipment name, service level, carrier tag, partner tag, delivery ID, dest province |
| Rhode Skin | Shipment name, BOL number, dest port, storage free days, storage/leakage charges |
| Bosch | Flex ID, delivery ID, entity, cartage rate, FX rate + currency + pickup date |

---

## Output Files

```
output/
├── invoice_notes_export.csv    # All generated notes — for review and copy-paste into system
└── populated_notes.json        # Structured output with full field data
```

### `invoice_notes_export.csv` columns
`flex_id`, `client`, `mode`, `awb`, `invoice_date`, `total_usd`, `fields_populated`, `invoice_note`

---

## Usage

### Requirements

```bash
pip3 install anthropic
```

### Run (generate mock data + run agent)

```bash
python3 run.py
```

### Other modes

```bash
python3 run.py --mock    # generate mock manifest only
python3 run.py --agent   # run agent only (data/manifest.json must exist)
```

---

## Mock Data

`mock_data.py` generates `data/manifest.json` with ~18 shipments distributed across the six supported clients, each with all required fields pre-populated.

---

## Project Structure

```
InvoiceNotesAgent/
├── agent.py        # Claude tool-use loop (Anthropic SDK / AWS Bedrock)
├── tools.py        # 5 tool implementations
├── mock_data.py    # Generates data/manifest.json with client configs
└── run.py          # Entry point with --mock / --agent flags
```

---

## Auth

Uses AWS Bedrock by default (no API key needed if AWS credentials are configured). Set `ANTHROPIC_API_KEY` to use the Anthropic API directly instead.

---

## Dashboard

This agent is integrated into the [Project Umbra Dashboard](https://github.com/garyhe231/UmbraDashboard). The dashboard reads `output/invoice_notes_export.csv` and shows note counts by client with a truncated preview of each generated note.
