import os
import re
import random
from typing import Dict, Any, Optional


HS_CODE_RE = re.compile(r"\b(\d{6})\b")
# Extract "Exporter Name: <value>" and "Importer Name: <value>" robustly.
EXPORTER_RE = re.compile(r"\bExporter\s*Name\s*:\s*(.+?)(?:\n|$)", re.IGNORECASE)
IMPORTER_RE = re.compile(r"\bImporter\s*Name\s*:\s*(.+?)(?:\n|$)", re.IGNORECASE)
VALUE_RE = re.compile(
    r"(?:Total\s*Invoice\s*Value|Invoice\s*Value|Value)[:\s]*([A-Z]{3}\s*)?(\d[\d,]*)(?:\.\d{2})?",
    re.IGNORECASE,
)
QTY_RE = re.compile(r"(?:Qty|Quantity)[:\s]+(\d[\d,]*)", re.IGNORECASE)


def _mock_ocr_text(country: str, filename: str) -> str:
    """
    Demo-only OCR text. We generate deterministic-ish values from filename + country
    so the UI can show realistic extraction/anomalies without external API keys.
    """
    country = (country or "IN").upper()
    seed = sum(ord(c) for c in (country + "::" + filename))
    rng = random.Random(seed)

    lower_name = (filename or "").lower()
    force_unknown_hs = "invalid" in lower_name or "unknown" in lower_name
    missing_qty = "missing_qty" in lower_name or "missingquantity" in lower_name
    missing_parties = "missing_parties" in lower_name or "missingparty" in lower_name

    if "ae" in lower_name or country == "AE":
        hs_code = "999999" if force_unknown_hs else rng.choice(["847130", "850440", "030269"])  # known-ish codes
        exporter = rng.choice(["Al Noor Traders LLC", "Dubai Exporters FZCO", "Sahara Exports FZCO"])
        importer = rng.choice(["Global Trade DMCC", "Sahara Imports LLC", "Northwind Importers"])
        currency = "AED"
        value = rng.choice([120000, 220000, 75000])
    else:
        hs_code = "999999" if force_unknown_hs else rng.choice(["100630", "847130", "940161"])  # include a common 6-digit form
        exporter = rng.choice(["Suryam Exports Pvt Ltd", "Nilekani Trading Co", "Northwind Export Co"])
        importer = rng.choice(["Northwind Importers", "Blue Ocean LLC", "Global Trade DMCC"])
        currency = "INR"
        value = rng.choice([480000, 1200000, 230000])  # sometimes outside typical range

    qty = rng.choice([50, 120, 300, 75])
    lines = [
        f"Invoice\n"
        f"Country: {country}\n"
    ]

    if not missing_parties:
        lines.append(f"Exporter Name: {exporter}\n")
        lines.append(f"Importer Name: {importer}\n")
    else:
        # Provide incomplete info to trigger missing-field anomalies.
        lines.append(f"Exporter Name: \n")
        lines.append(f"Importer Name: \n")

    lines.extend(
        [
            f"HS Code: {hs_code}\n",
            f"Total Invoice Value: {currency} {value}\n",
        ]
    )

    if not missing_qty:
        lines.append(f"Quantity: {qty}\n")

    return "".join(lines)


def _parse_fields_from_text(raw_text: str) -> Dict[str, Any]:
    raw_text = raw_text or ""

    hs_match = HS_CODE_RE.search(raw_text)
    hs_code: Optional[str] = hs_match.group(1) if hs_match else None

    exporter_match = EXPORTER_RE.search(raw_text)
    exporter_name: Optional[str] = exporter_match.group(1).strip() if exporter_match else None

    importer_match = IMPORTER_RE.search(raw_text)
    importer_name: Optional[str] = importer_match.group(1).strip() if importer_match else None

    value_match = VALUE_RE.search(raw_text)
    invoice_value: Optional[float] = None
    if value_match:
        # value_match groups: (currency optional), (digits)
        digits = value_match.group(2).replace(",", "")
        try:
            invoice_value = float(digits)
        except ValueError:
            invoice_value = None

    qty_match = QTY_RE.search(raw_text)
    quantity: Optional[int] = None
    if qty_match:
        try:
            quantity = int(qty_match.group(1).replace(",", ""))
        except ValueError:
            quantity = None

    return {
        "hs_code": hs_code,
        "invoice_value": invoice_value,
        "exporter_name": exporter_name,
        "importer_name": importer_name,
        "quantity": quantity,
    }


def extract_fields_from_file(
    file_bytes: bytes,
    filename: str,
    country: str = "IN",
) -> Dict[str, Any]:
    """
    Extracts invoice fields from an uploaded document.

    For the hackathon demo we use mock extraction unless a Vision API key is provided.
    """
    api_key = os.getenv("GOOGLE_CLOUD_VISION_API_KEY", "").strip()
    # In practice Google Vision uses credentials; we keep this check as the demo "switch".
    use_live = bool(api_key) and os.getenv("CLEARFLOW_VISION_LIVE", "").strip().lower() == "true"

    raw_text: str
    live_ok = False
    if use_live:
        try:
            # Optional live integration. If credentials are missing, we fall back safely.
            from google.cloud import vision  # type: ignore

            client = vision.ImageAnnotatorClient()
            image = vision.Image(content=file_bytes)
            response = client.text_detection(image=image)
            if response.error.message:
                raise RuntimeError(response.error.message)

            raw_text = (response.text_annotations[0].description or "") if response.text_annotations else ""
            live_ok = True
        except Exception:
            raw_text = _mock_ocr_text(country=country, filename=filename)
    else:
        raw_text = _mock_ocr_text(country=country, filename=filename)

    fields = _parse_fields_from_text(raw_text)

    # Include the raw text for transparency/debug (frontend doesn't show it by default).
    fields["raw_text"] = raw_text
    fields["ocr_mode"] = "live" if live_ok else "mock"
    return fields

