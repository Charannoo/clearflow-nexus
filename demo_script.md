# ClearFlow AI Demo Script (3 minutes)

## 0:00 – Introduce the problem (0:30)
- “SME exporters face customs clearance delays because they handle invoices and supporting documents manually.”
- “That increases compliance risk (wrong HS classification, missing fields) and causes expensive rework.”
- “ClearFlow AI helps SMEs by extracting key data automatically and flagging anomalies before filing.”

## 0:30 – Show the upload page (0:30)
- “Here’s the ClearFlow AI web app.”
- “For this hackathon demo, the geography is fixed to India so we can focus on SME customs workflows end-to-end.”

## 1:00 – Upload a document and show processing (0:30)
- “I’ll select a commercial invoice and upload it for India (IN).”
- “The backend runs OCR extraction (mocked for this prototype demo) and returns structured fields.”
- “While processing, we keep the UI responsive.”

## 1:30 – Display extracted fields and anomalies (0:30)
- “Now we see the extracted fields: HS code, invoice value, exporter, importer, and quantity.”
- “Below that, anomalies are shown with severity.”
- “If there’s a sanctions match, it’s flagged as HIGH; invalid HS codes also show as HIGH.”
- “If the value is outside the typical HS range, it shows as MEDIUM.”
- “If mandatory fields are missing, we show LOW severity warnings.”

## 2:00 – Generate and download declaration (0:30)
- “Next, the user clicks ‘Generate Declaration’.”
- “We download a pre-filled JSON declaration that includes extracted fields and anomalies as warnings.”
- “There’s also a clear note: a customs officer/forwarder must verify details before filing.”

## 2:30 – Explain scalability, multi-country, and sustainability (0:20)
- “This design scales from 10 to 10,000 users by moving OCR into async jobs (Celery + Redis) and scaling worker pools independently.”
- “Although this demo is India-only, the rules engine is multi-geography ready: each country can have its own `hs_codes.csv` and `sanctions.csv` under `backend/data/<COUNTRY>/`.”
- “Sustainability: digital processing reduces paperwork—this demo shows ~5 sheets saved and ~0.2 kg CO2 reduction per submission versus physical courier.”

## 2:50 – Call to action / conclusion (0:10)
- “ClearFlow AI reduces compliance risk and turnaround time for SMEs.”
- “Next step would be replacing mock OCR with real OCR and expanding country rule sets.”

