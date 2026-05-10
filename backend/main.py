import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .ocr import extract_fields_from_file
from .anomaly_detection import detect_anomalies
from .db import init_db, insert_submission


app = FastAPI(title="ClearFlow AI – Smart Customs Clearance for SMEs")

origins = os.getenv("CLEARFLOW_CORS_ORIGINS", "*")
if origins.strip() == "*":
    cors_origins = ["*"]
else:
    cors_origins = [o.strip() for o in origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    # Initialize the local prototype DB (SQLite).
    init_db()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@app.post("/api/upload")
async def upload(
    file: UploadFile = File(...),
    country: str = Form("IN"),
    document_type: str = Form("commercial_invoice"),
) -> JSONResponse:
    """
    Upload a commercial document (invoice / packing list).

    Prototype behaviour:
    - OCR is simulated via deterministic regex-based extraction unless a Vision key is enabled.
    - Rules are applied from country-specific CSV rule sets.
    - Store a submission record in SQLite for demo/scalability narrative.
    """
    try:
        raw_bytes = await file.read()
        filename = file.filename or "uploaded_document"
        # India-only demo scope for current hackathon submission.
        country = "IN"

        extracted = extract_fields_from_file(
            file_bytes=raw_bytes,
            filename=filename,
            country=country,
        )

        anomalies = detect_anomalies(extracted, country=country)

        submission_id = str(uuid.uuid4())
        created_at = _utc_now_iso()

        insert_submission(
            submission_id=submission_id,
            created_at=created_at,
            country=country,
            filename=filename,
            extracted=extracted,
            anomalies=anomalies,
        )

        # Sustainability estimates (prototype constants; see README for assumptions).
        sustainability = {
            "paper_saved_sheets": 5,
            "co2_reduction_kg": 0.2,
            "message": "This digital submission saved ~5 sheets of paper and reduced CO₂ by ~0.2 kg compared to physical courier.",
        }

        return JSONResponse(
            {
                "submission_id": submission_id,
                "country": country,
                "document_type": document_type,
                "extracted": extracted,
                "anomalies": anomalies,
                "sustainability": sustainability,
            }
        )
    except Exception as e:
        return JSONResponse(status_code=400, content={"error": str(e)})

