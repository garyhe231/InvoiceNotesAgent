"""
Generate mock shipment + invoice data for testing the Invoice Notes Auto-Population Agent.
Covers 6 clients: Cisco, Meraki, Climax Molybdenum, Extreme Networks, Rhode Skin, Bosch.
Each client has different required fields in their invoice notes.
"""

import json
import random
from pathlib import Path
from datetime import date, timedelta

# ── Client note templates (what each client requires in invoice notes) ──────

CLIENT_CONFIGS = {
    "Cisco": {
        "mode": "Air",
        "required_fields": ["shipment_name", "origin_port", "dest_port", "service_level",
                            "acas_fee", "in_bond_fee", "origin_screening_rate"],
        "note_template": (
            "Shipment: {shipment_name} | Lane: {origin_port}→{dest_port} | "
            "Service Level: {service_level} | ACAS/AMS: ${acas_fee} | "
            "In-Bond: ${in_bond_fee} | Origin Screening: ${origin_screening_rate}/kg"
        ),
    },
    "Meraki": {
        "mode": "Ocean",
        "required_fields": ["flex_id", "service_level", "carrier", "partner_tag",
                            "gri_included", "route_notes"],
        "note_template": (
            "FlexID: {flex_id} | Service Level: {service_level} | "
            "Carrier: {carrier} | Partner: {partner_tag} | "
            "GRI Bundled: {gri_included} | Route: {route_notes}"
        ),
    },
    "Climax Molybdenum": {
        "mode": "Ocean",
        "required_fields": ["flex_id", "gate_in_date", "container_rate", "chassis_days",
                            "ths_charge", "lane_id"],
        "note_template": (
            "FlexID: {flex_id} | Gate-In: {gate_in_date} | "
            "Container Rate: ${container_rate}/CBM | Chassis Days: {chassis_days} | "
            "THS: ${ths_charge} | Lane: {lane_id}"
        ),
    },
    "Extreme Networks": {
        "mode": "Air",
        "required_fields": ["shipment_name", "service_level", "carrier_tag",
                            "partner_tag", "delivery_id", "dest_province"],
        "note_template": (
            "Shipment: {shipment_name} | Service Level: {service_level} | "
            "Carrier: {carrier_tag} | Partner: {partner_tag} | "
            "Delivery ID: {delivery_id} | Dest Province: {dest_province}"
        ),
    },
    "Rhode Skin": {
        "mode": "Air",
        "required_fields": ["shipment_name", "bol_number", "leakage_charge",
                            "storage_free_days", "storage_charge", "dest_port"],
        "note_template": (
            "Shipment: {shipment_name} | BOL: {bol_number} | "
            "Dest: {dest_port} | Free Days: {storage_free_days} | "
            "Storage Charge: ${storage_charge} | Leakage: ${leakage_charge}"
        ),
    },
    "Bosch": {
        "mode": "Ocean",
        "required_fields": ["flex_id", "delivery_id", "fx_rate", "fx_currency",
                            "fx_pickup_date", "cartage_rate", "entity"],
        "note_template": (
            "FlexID: {flex_id} | Delivery ID: {delivery_id} | "
            "Entity: {entity} | Cartage Rate: ${cartage_rate}/cwt | "
            "FX Rate: {fx_rate} {fx_currency} (pickup: {fx_pickup_date})"
        ),
    },
}

CARRIERS = ["United Airlines Cargo", "Lufthansa Cargo", "FedEx Freight", "COSCO", "Maersk", "Evergreen"]
PARTNERS = ["Flexport Partner A", "Flexport Partner B", "Origin Agent C"]
PROVINCES = ["British Columbia", "Ontario", "Alberta", "Quebec"]
ENTITIES = ["Robert Bosch GmbH", "Bosch US", "Bosch Canada"]
LANES = ["CNSHA→USLAX", "CNNBO→USLAX", "DEHAM→USLAX", "JPNRT→USLAX"]


def _rand_flex_id():
    return f"FLX-{random.randint(10020000, 10029999)}"


def _rand_date(start_offset=-14, end_offset=0):
    d = date.today() + timedelta(days=random.randint(start_offset, end_offset))
    return d.strftime("%Y-%m-%d")


def _rand_awb(mode):
    if mode == "Air":
        return f"176-{random.randint(10000000, 99999999)}"
    return f"MBOL-{random.randint(100000, 999999)}"


def generate_shipments():
    shipments = []
    for client, cfg in CLIENT_CONFIGS.items():
        for i in range(3):  # 3 shipments per client
            flex_id = _rand_flex_id()
            mode = cfg["mode"]
            awb = _rand_awb(mode)
            shipment = {
                "flex_id": flex_id,
                "client": client,
                "mode": mode,
                "awb": awb,
                "hawb": f"HWB-{random.randint(1000, 9999)}",
                "shipment_name": f"{client[:3].upper()}-{random.randint(100000, 999999)}",
                "invoice_date": _rand_date(-7, 0),
                "total_usd": round(random.uniform(800, 8000), 2),
                # Cisco fields
                "origin_port": random.choice(["PVG", "SHE", "HKG", "NRT", "FRA"]),
                "dest_port": random.choice(["LAX", "ORD", "JFK", "SEA"]),
                "service_level": random.choice(["Express", "Standard", "Economy", "Priority"]),
                "acas_fee": 35.00,
                "in_bond_fee": 0.34,
                "origin_screening_rate": 0.34,
                # Meraki fields
                "carrier": random.choice(CARRIERS),
                "partner_tag": random.choice(PARTNERS),
                "gri_included": random.choice(["Yes", "No"]),
                "route_notes": f"{random.choice(LANES)} via {random.choice(['Direct', 'Transship'])}",
                # Climax fields
                "gate_in_date": _rand_date(-10, -1),
                "container_rate": round(random.uniform(55, 85), 2),
                "chassis_days": random.randint(0, 6),
                "ths_charge": round(random.uniform(150, 450), 2),
                "lane_id": random.choice(LANES),
                # Extreme Networks fields
                "carrier_tag": random.choice(["UA", "LH", "CX", "QF"]),
                "delivery_id": f"DEL-{random.randint(10000, 99999)}",
                "dest_province": random.choice(PROVINCES),
                # Rhode Skin fields
                "bol_number": f"BOL{random.randint(1000000, 9999999)}",
                "leakage_charge": round(random.uniform(0, 300), 2),
                "storage_free_days": random.choice([5, 7, 10]),
                "storage_charge": round(random.uniform(0, 500), 2),
                # Bosch fields
                "fx_rate": round(random.uniform(0.95, 1.15), 4),
                "fx_currency": "EUR/USD",
                "fx_pickup_date": _rand_date(-10, -3),
                "cartage_rate": round(random.uniform(8.5, 14.5), 2),
                "entity": random.choice(ENTITIES),
            }
            shipments.append(shipment)
    return shipments


def setup_mock_data():
    Path("data").mkdir(exist_ok=True)
    shipments = generate_shipments()
    manifest = {
        "generated_at": date.today().strftime("%Y-%m-%d"),
        "shipment_count": len(shipments),
        "clients": list(CLIENT_CONFIGS.keys()),
        "client_configs": CLIENT_CONFIGS,
        "shipments": shipments,
    }
    Path("data/manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Generated {len(shipments)} shipments across {len(CLIENT_CONFIGS)} clients")
    for client in CLIENT_CONFIGS:
        count = sum(1 for s in shipments if s["client"] == client)
        print(f"  {client}: {count} shipments")
    return manifest


if __name__ == "__main__":
    setup_mock_data()
