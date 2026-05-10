import csv
import os
from dataclasses import dataclass
from typing import Dict, List, Any, Optional, Tuple


@dataclass(frozen=True)
class Anomaly:
    type: str
    severity: str  # high | medium | low
    message: str

    def as_dict(self) -> Dict[str, str]:
        return {"type": self.type, "severity": self.severity, "message": self.message}


def _load_csv_rows(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return [row for row in reader]


def _resolve_rules_paths(country: str) -> Tuple[str, str]:
    """
    Multi-geography ready:
    - default: backend/hs_codes.csv and backend/sanctions.csv
    - optional override: backend/data/<CC>/hs_codes.csv and backend/data/<CC>/sanctions.csv
    """
    base_dir = os.path.dirname(__file__)
    cc = (country or "IN").upper()

    default_hs = os.path.join(base_dir, "hs_codes.csv")
    default_sanctions = os.path.join(base_dir, "sanctions.csv")

    override_dir = os.path.join(base_dir, "data", cc)
    override_hs = os.path.join(override_dir, "hs_codes.csv")
    override_sanctions = os.path.join(override_dir, "sanctions.csv")

    hs_path = override_hs if os.path.exists(override_hs) else default_hs
    sanctions_path = override_sanctions if os.path.exists(override_sanctions) else default_sanctions
    return hs_path, sanctions_path


def _load_rules(country: str) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, str]]]:
    hs_path, sanctions_path = _resolve_rules_paths(country)
    hs_rows = _load_csv_rows(hs_path)
    sanctions_rows = _load_csv_rows(sanctions_path)

    hs_map: Dict[str, Dict[str, Any]] = {}
    for row in hs_rows:
        code = (row.get("code") or "").strip()
        if not code:
            continue
        try:
            typical_min = float((row.get("typical_min") or "").strip())
        except ValueError:
            typical_min = None
        try:
            typical_max = float((row.get("typical_max") or "").strip())
        except ValueError:
            typical_max = None
        hs_map[code] = {
            "description": (row.get("description") or "").strip(),
            "typical_min": typical_min,
            "typical_max": typical_max,
        }

    return hs_map, sanctions_rows


def _name_matches_sanction(target_name: str, sanction_name: str) -> bool:
    if not target_name or not sanction_name:
        return False
    target = target_name.lower()
    sanction = sanction_name.lower()
    return sanction in target or target in sanction


def detect_anomalies(fields: Dict[str, Any], country: str = "IN") -> List[Dict[str, str]]:
    hs_map, sanctions_rows = _load_rules(country)

    anomalies: List[Anomaly] = []

    hs_code = (fields.get("hs_code") or "").strip()
    exporter_name = (fields.get("exporter_name") or "").strip()
    importer_name = (fields.get("importer_name") or "").strip()
    invoice_value = fields.get("invoice_value")
    quantity = fields.get("quantity")

    mandatory_fields_missing = []
    for key, label in [
        ("hs_code", "HS code"),
        ("exporter_name", "Exporter name"),
        ("importer_name", "Importer name"),
        ("invoice_value", "Invoice value"),
        ("quantity", "Quantity"),
    ]:
        v = fields.get(key)
        if v is None or (isinstance(v, str) and not v.strip()):
            mandatory_fields_missing.append(label)

    if mandatory_fields_missing:
        anomalies.append(
            Anomaly(
                type="missing_fields",
                severity="low",
                message="Missing mandatory fields: " + ", ".join(mandatory_fields_missing),
            )
        )

    # High severity: invalid HS code
    if hs_code:
        if hs_code not in hs_map:
            anomalies.append(
                Anomaly(
                    type="invalid_hs_code",
                    severity="high",
                    message=f"HS code {hs_code} not found in the rules list for {country}.",
                )
            )

    # High severity: sanctions hits (exporter or importer matches sanctions list)
    # Case-insensitive partial match.
    for row in sanctions_rows:
        sanc_name = (row.get("name") or "").strip()
        reason = (row.get("reason") or "").strip()
        sanc_country = (row.get("country") or "").strip()

        # If sanctions.csv is multi-geo, we could filter; for demo we keep it per-country folder.
        # Still, allow a best-effort filter if the CSV includes a country column.
        if sanc_country and sanc_country.upper() != (country or "IN").upper():
            continue

        if _name_matches_sanction(exporter_name, sanc_name) or _name_matches_sanction(importer_name, sanc_name):
            party = "exporter" if _name_matches_sanction(exporter_name, sanc_name) else "importer"
            anomalies.append(
                Anomaly(
                    type="sanctions_hit",
                    severity="high",
                    message=f"Sanctions match: {party} '{sanc_name}' ({reason}).",
                )
            )
            # Avoid duplicates if multiple sanction rows match the same party.
            # (In real systems we'd provide a more complete list.)
            break

    # Medium severity: value anomaly (only if HS is known and min/max exist)
    if hs_code in hs_map and invoice_value is not None:
        typical_min = hs_map[hs_code].get("typical_min")
        typical_max = hs_map[hs_code].get("typical_max")
        if typical_min is not None and invoice_value < typical_min:
            anomalies.append(
                Anomaly(
                    type="value_out_of_range",
                    severity="medium",
                    message=f"Invoice value {invoice_value:.2f} is below typical minimum {typical_min:.2f} for HS {hs_code}.",
                )
            )
        if typical_max is not None and invoice_value > typical_max:
            anomalies.append(
                Anomaly(
                    type="value_out_of_range",
                    severity="medium",
                    message=f"Invoice value {invoice_value:.2f} is above typical maximum {typical_max:.2f} for HS {hs_code}.",
                )
            )

    return [a.as_dict() for a in anomalies]

