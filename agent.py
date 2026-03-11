"""
Invoice Notes Auto-Population Agent
Uses Claude with tool use to batch-populate required invoice note fields
for Cisco, Meraki, Climax, Extreme Networks, Rhode Skin, and Bosch shipments.

Solves Project Umbra finding 2.2: operators manually copy-paste shipment data
into invoice notes before sharing, blocking autoshare for ~6 major clients.
"""

import json
import os
import anthropic
import tools

if os.environ.get("ANTHROPIC_API_KEY"):
    client = anthropic.Anthropic()
    MODEL = "claude-opus-4-6"
else:
    client = anthropic.AnthropicBedrock(aws_region="us-east-1")
    MODEL = "arn:aws:bedrock:us-east-1:013986332596:application-inference-profile/gdsg22td462g"

# ── Tool definitions ────────────────────────────────────────────────────────

TOOLS = [
    {
        "name": "load_manifest",
        "description": "Load the shipment manifest to see all pending invoices and each client's required invoice note fields.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "lookup_shipment_data",
        "description": "Look up all structured fields for a specific shipment by Flex ID. Returns the field values and note template for that client.",
        "input_schema": {
            "type": "object",
            "properties": {
                "flex_id": {"type": "string", "description": "The Flexport shipment ID (e.g. FLX-10023451)"},
            },
            "required": ["flex_id"],
        },
    },
    {
        "name": "generate_invoice_note",
        "description": "Generate the formatted invoice note for a single shipment by filling the client's note template with the shipment's field values.",
        "input_schema": {
            "type": "object",
            "properties": {
                "flex_id":        {"type": "string", "description": "Flexport shipment ID"},
                "client":         {"type": "string", "description": "Client name"},
                "field_values":   {"type": "object", "description": "Dict of field name → value for the note template"},
                "note_template":  {"type": "string", "description": "The client's note template string"},
            },
            "required": ["flex_id", "client", "field_values", "note_template"],
        },
    },
    {
        "name": "populate_invoice_notes",
        "description": "Batch-populate invoice notes for all shipments in the manifest (or a specified list). Saves results to output/populated_notes.json.",
        "input_schema": {
            "type": "object",
            "properties": {
                "shipment_flex_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of Flex IDs to process. If omitted, processes all shipments.",
                },
            },
            "required": [],
        },
    },
    {
        "name": "export_results",
        "description": "Export all populated invoice notes to a CSV file for operator review.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
]

# ── Tool dispatcher ─────────────────────────────────────────────────────────

def dispatch(tool_name: str, tool_input: dict) -> str:
    fn = {
        "load_manifest":         tools.load_manifest,
        "lookup_shipment_data":  tools.lookup_shipment_data,
        "generate_invoice_note": tools.generate_invoice_note,
        "populate_invoice_notes":tools.populate_invoice_notes,
        "export_results":        tools.export_results,
    }.get(tool_name)

    if fn is None:
        return json.dumps({"error": f"Unknown tool: {tool_name}"})
    try:
        result = fn(**tool_input)
        return json.dumps(result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


# ── Agent loop ──────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are the Invoice Notes Auto-Population Agent for Flexport.

Your job is to automatically populate invoice notes for all pending shipments
across multiple GR clients: Cisco, Meraki, Climax Molybdenum, Extreme Networks, Rhode Skin, and Bosch.

Each client requires specific structured data in their invoice notes before invoices can be shared.
Today operators copy-paste this data manually — you automate that entirely.

Workflow:
1. Load the manifest to understand pending shipments and each client's required fields
2. Batch-populate all invoice notes using the correct template for each client
3. Export results to CSV for operator review
4. Report a clean summary: total notes generated, breakdown by client, any errors

Be concise and professional. Flag any missing fields or errors clearly."""


def run_agent(user_message: str = "Populate invoice notes for all pending shipments."):
    print(f"\n{'='*60}")
    print("Invoice Notes Auto-Population Agent")
    print(f"{'='*60}\n")

    messages = [{"role": "user", "content": user_message}]

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        for block in response.content:
            if hasattr(block, "text"):
                print(block.text)

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(f"\n▶ {block.name}({json.dumps(block.input) if block.input else ''})")
                    result_str = dispatch(block.name, block.input)
                    result_data = json.loads(result_str)

                    if result_data.get("ok") is False:
                        print(f"  ✗ {result_data.get('error', 'Failed')}")
                    else:
                        _print_result_summary(block.name, result_data)

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_str,
                    })

            # Serialize assistant content to plain dicts
            assistant_content = []
            for block in response.content:
                if block.type == "text":
                    assistant_content.append({"type": "text", "text": block.text})
                elif block.type == "tool_use":
                    assistant_content.append({
                        "type": "tool_use",
                        "id": block.id,
                        "name": block.name,
                        "input": block.input,
                    })

            messages.append({"role": "assistant", "content": assistant_content})
            messages.append({"role": "user", "content": tool_results})


def _print_result_summary(tool_name: str, result: dict):
    if tool_name == "load_manifest":
        print(f"  ✓ {result['shipment_count']} shipments | {len(result['clients'])} clients: {', '.join(result['clients'])}")
    elif tool_name == "lookup_shipment_data":
        print(f"  ✓ {result['flex_id']} ({result['client']}) | {len(result['required_fields'])} required fields")
    elif tool_name == "generate_invoice_note":
        preview = result['invoice_note'][:80] + "..." if len(result.get('invoice_note', '')) > 80 else result.get('invoice_note', '')
        print(f"  ✓ {result['flex_id']}: \"{preview}\"")
    elif tool_name == "populate_invoice_notes":
        print(f"  ✓ Generated {result['notes_generated']}/{result['total_shipments']} notes | Errors: {len(result['errors'])}")
        if result.get("errors"):
            for e in result["errors"]:
                print(f"    ✗ {e.get('flex_id')} ({e.get('client')}): {e.get('error') or e.get('missing_fields')}")
    elif tool_name == "export_results":
        print(f"  ✓ CSV exported: {result['csv_path']} | {result['total_notes']} notes")
        for client, count in result.get("by_client", {}).items():
            print(f"    · {client}: {count}")
