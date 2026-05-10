# ClearFlow AI – Smart Customs Clearance for SMEs (Hackathon Prototype)

This prototype demonstrates an AI-powered customs clearance assistant for small exporters:
- Upload commercial documents (invoice / packing list)
- Extract key fields (HS code, invoice value, exporter/importer, quantity) via OCR (mocked for demo)
- Validate against configurable rules (HS ranges + sanctions list per country)
- Detect anomalies (invalid HS, sanctions hits, value out of range, missing fields)
- Generate a downloadable pre-filled declaration (JSON) for SME review

## Live demo mode vs mock mode

For hackathon speed, OCR runs in **mock mode** unless you explicitly enable live Vision.
To keep the prototype fully runnable without external credentials:
- No Google Cloud key is required.
- The system generates deterministic OCR-like text and parses fields with regex.

If you want to wire a real OCR later:
- add a Vision implementation in `backend/ocr.py`
- set `CLEARFLOW_VISION_LIVE=true` and provide Vision credentials in your environment

## Repository layout

- Backend: `backend/` (FastAPI)
- Frontend: `frontend/` (React + Tailwind)
- Current geography in this demo: India (`IN`) only

## Run locally (without Docker)

### 1) Backend

From the project root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt

uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 2) Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

The frontend calls `POST /api/upload` and uses Vite proxy to reach the backend.

## Run with Docker Compose

From the project root:

```powershell
docker compose up --build
```

Ports:
- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`

## API: upload endpoint

`POST /api/upload`

Form fields:
- `file` (multipart file)
- `country` (accepted for compatibility, currently forced to `IN` in backend)
- `document_type` (optional, defaults to `commercial_invoice`)

Response:
- `extracted`: parsed fields
- `anomalies`: list of warnings with `severity` (`high|medium|low`)
- `sustainability`: paper saved and CO2 reduction estimate

## Anomaly detection (how it maps to real customs work)

The backend loads two rule sets per country:
- `hs_codes.csv`: known HS codes with typical value ranges
- `sanctions.csv`: sanctioned entities (name + country + reason)

It then flags:
- **High**: sanctions hits (exporter/importer partial match) and invalid HS code
- **Medium**: invoice value below/above typical min/max for that HS
- **Low**: missing mandatory fields

## Multi-geography extension path

This hackathon build is intentionally locked to India (`IN`) for focused judging and cleaner demo reliability.

The rule engine is still designed so multi-country rollout is straightforward:
- Add country-specific folders like `backend/data/<CC>/`
- Provide per-country `hs_codes.csv` and `sanctions.csv`
- Re-enable country selection in the frontend and remove the `country = "IN"` lock in `backend/main.py`

Future extension notes:
- translation of fields (local language exporter/importer names)
- currency conversion normalization
- local regulation variations (permit requirements, embargo logic, etc.)

## Scalability (10 to 10,000 users)

Prototype now uses:
- async FastAPI request handling
- local SQLite persistence (single-node prototype)

Production-ready architecture:
1. **OCR & extraction as async jobs**
   - enqueue OCR/doc parsing tasks to **Celery + Redis**
   - separate worker pool scales independently from API
2. **Document storage**
   - upload files to object storage (e.g., S3/GCS)
   - store only metadata + extracted fields in DB
3. **Database scaling**
   - replace SQLite with **PostgreSQL**
   - shard by country (or tenant) to reduce contention
   - add read replicas for listing/report pages
4. **API rate limiting**
   - enforce at the gateway (example: `10/min per user`)
   - protects OCR workers and prevents abuse
5. **Auto-scaling**
   - scale backend instances on CPU/RPS
   - scale worker nodes on queue depth

Text diagram:

```text
                +-------------------+
                |  Load Balancer   |
                +---------+---------+
                          |
                 +--------v---------+
                 | FastAPI Instances|
                 +---+---------+---+
                     |         |
          +----------v--+   +--v-----------+
          |  OCR Job     |   | Shared DB   |
          | Queue (Celery)|   | (Postgres)  |
          +----------+---+   +--------------+
                     |
           +---------v----------+
           | OCR Workers (autos) |
           +----------------------+
```

## Sustainability calculations (prototype assumptions)

For demo purposes the frontend shows:
> “This digital submission saved ~5 sheets of paper and reduced CO₂ by ~0.2 kg compared to physical courier.”

Assumptions used to produce the estimate (see `backend/main.py`):
- Typical SME shipment uses ~5 sheets for manual declarations/supporting paperwork.
- Digital submission replaces one physical courier/document movement.
- Courier-related CO2 for that movement is approximated as ~0.2 kg per shipment.

In a production system you could:
- compute by document type and destination distance
- integrate with carrier emission factors
- show per-user annual savings trends

## Original work note

This prototype is built during the hackathon.
We used AI assistance for scaffolding and implementation details, but the overall product design, rule validation approach, and end-to-end integration (upload → extract → validate → anomalies → declaration download) are original to this submission.

## Demo checklist (what to show judges)

1. Demo country is fixed to India (`IN`)
2. Upload a document
3. Show extracted fields
4. Show anomalies (sanctions/HS/value/missing fields)
5. Click “Generate Declaration” and download the pre-filled JSON
6. Mention scalability, multi-geo rule sets, and sustainability impact

