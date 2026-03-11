"""
Tools for the Invoice Notes Auto-Population Agent.

Tool catalogue:
  load_manifest           - load shipments + client note configs
  lookup_shipment_data    - look up all structured fields for a shipment
  generate_invoice_note   - use AI to compose the formatted invoice note for a client
  populate_invoice_notes  - batch: generate notes for all shipments, write results
  export_results          - write populated notes to CSV + JSON for review
"""

import csv
import json
from datetime import date
from pathlib import Path
from typing import Optional

DATA_DIR   = Path("data")
OUTPUT_DIR = Path("output")


# ── helpers ────────────────────────────────────────────────────────────────

def _load_manifest_data() -> dict:
    path = DATA_DIR / "manifest.json"
    if not path.exists():
        raise FileNotFoundError("data/manifest.json not found — run mock_data.py first")
    return json.loads(path.read_text())


# ── tools ──────────────────────────────────────────────────────────────────

def load_manifest() -> dict:
    """Load manifest and return summary of shipments and client configs."""
    manifest = _load_manifest_data()
    return {
        "ok": True,
        "generated_at": manifest["generated_at"],
        "shipment_count": manifest["shipment_count"],
        "clients": manifest["clients"],
        "client_required_fields": {
            client: cfg["required_fields"]
            for client, cfg in manifest["client_configs"].items()
        },
        "shipments_preview": [
            {"flex_id": s["flex_id"], "client": s["client"], "mode": s["mode"], "awb": s["awb"]}
            for s in manifest["shipments"][:5]
        ],
    }


def lookup_shipment_data(flex_id: str) -> dict:
    """
    Look up all available structured data for a shipment by Flex ID.
    Returns all fields that can be used to populate invoice notes.
    """
    manifest = _load_manifest_data()
    shipment = next((s for s in manifest["shipments"] if s["flex_id"] == flex_id), None)
    if not shipment:
        return {"ok": False, "error": f"Shipment not found: {flex_id}"}

    client = shipment["client"]
    cfg = manifest["client_configs"].get(client, {})
    required = cfg.get("required_fields", [])

    # Extract only the fields relevant to this client
    relevant_data = {k: shipment[k] for k in required if k in shipment}

    return {
        "ok": True,
        "flex_id": flex_id,
        "client": client,
        "mode": shipment["mode"],
        "awb": shipment["awb"],
        "invoice_date": shipment["invoice_date"],
        "total_usd": shipment["total_usd"],
        "required_fields": required,
        "field_values": relevant_data,
        "note_template": cfg.get("note_template", ""),
    }


def generate_invoice_note(flex_id: str, field_values: dict, note_template: str, client: str) -> dict:
    """
    Generate the formatted invoice note for a shipment by filling the template
    with the provided field values.
    """
    try:
        note = note_template.format(**field_values)
        return {
            "ok": True,
            "flex_id": flex_id,
            "client": client,
            "invoice_note": note,
            "fields_used": list(field_values.keys()),
        }
    except KeyError as e:
        return {
            "ok": False,
            "flex_id": flex_id,
            "error": f"Missing field in template: {e}",
        }


def populate_invoice_notes(shipment_flex_ids: Optional[list] = None) -> dict:
    """
    Batch-populate invoice notes for all shipments (or a specified list of flex IDs).
    Returns all generated notes and a summary.
    """
    OUTPUT_DIR.mkdir(exist_ok=True)
    manifest = _load_manifest_data()
    shipments = manifest["shipments"]

    if shipment_flex_ids:
        shipments = [s for s in shipments if s["flex_id"] in shipment_flex_ids]

    results = []
    errors = []

    for s in shipments:
        client = s["client"]
        cfg = manifest["client_configs"].get(client, {})
        required = cfg.get("required_fields", [])
        template = cfg.get("note_template", "")

        field_values = {k: s[k] for k in required if k in s}
        missing = [k for k in required if k not in s]

        if missing:
            errors.append({"flex_id": s["flex_id"], "client": client, "missing_fields": missing})
            continue

        try:
            note = template.format(**field_values)
            results.append({
                "flex_id": s["flex_id"],
                "client": client,
                "mode": s["mode"],
                "awb": s["awb"],
                "invoice_date": s["invoice_date"],
                "total_usd": s["total_usd"],
                "invoice_note": note,
                "fields_populated": len(field_values),
            })
        except KeyError as e:
            errors.append({"flex_id": s["flex_id"], "client": client, "error": str(e)})

    # Save to output
    out_json = OUTPUT_DIR / "populated_notes.json"
    out_json.write_text(json.dumps(results, indent=2))

    return {
        "ok": True,
        "total_shipments": len(shipments),
        "notes_generated": len(results),
        "errors": errors,
        "output_file": str(out_json),
        "results": results,
    }


def export_results() -> dict:
    """
    Export the populated invoice notes to a CSV file for operator review.
    """
    OUTPUT_DIR.mkdir(exist_ok=True)
    json_path = OUTPUT_DIR / "populated_notes.json"

    if not json_path.exists():
        return {"ok": False, "error": "No results found — run populate_invoice_notes first"}

    results = json.loads(json_path.read_text())

    csv_path = OUTPUT_DIR / "invoice_notes_export.csv"
    fieldnames = ["flex_id", "client", "mode", "awb", "invoice_date",
                  "total_usd", "fields_populated", "invoice_note"]

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in results:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

    # Summary by client
    by_client = {}
    for r in results:
        by_client.setdefault(r["client"], 0)
        by_client[r["client"]] += 1

    return {
        "ok": True,
        "csv_path": str(csv_path),
        "total_notes": len(results),
        "by_client": by_client,
    }
