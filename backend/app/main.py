import ast
import json
import os
import re

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Some source files in this public dataset have minor inconsistencies
# (extra internal whitespace, a couple of typos) in the "Disease" column
# across different CSVs. normalize_disease() gives every file a single,
# consistent key so lookups always line up regardless of which file a
# disease name came from.
_TYPO_FIXES = {
    "peptic ulcer diseae": "Peptic ulcer disease",
}


def normalize_disease(name: str) -> str:
    cleaned = re.sub(r"\s+", " ", str(name)).strip()
    fixed = _TYPO_FIXES.get(cleaned.lower())
    return fixed if fixed else cleaned

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODEL_DIR = os.path.join(BASE_DIR, "model")

app = FastAPI(title="Disease Diagnosis System API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Load model + data at startup ----------
model = joblib.load(os.path.join(MODEL_DIR, "model.joblib"))
label_encoder = joblib.load(os.path.join(MODEL_DIR, "label_encoder.joblib"))
with open(os.path.join(MODEL_DIR, "symptom_list.json")) as f:
    SYMPTOM_LIST = json.load(f)

description_df = pd.read_csv(os.path.join(DATA_DIR, "description.csv"))
precautions_df = pd.read_csv(os.path.join(DATA_DIR, "precautions_df.csv"))
medications_df = pd.read_csv(os.path.join(DATA_DIR, "medications.csv"))
diets_df = pd.read_csv(os.path.join(DATA_DIR, "diets.csv"))
severity_df = pd.read_csv(os.path.join(DATA_DIR, "Symptom-severity.csv"))

for _df in (description_df, precautions_df, medications_df, diets_df):
    _df["Disease"] = _df["Disease"].apply(normalize_disease)

with open(os.path.join(DATA_DIR, "specialist_map.json")) as f:
    SPECIALIST_MAP = {normalize_disease(k): v for k, v in json.load(f).items()}
with open(os.path.join(DATA_DIR, "hospitals.json")) as f:
    HOSPITALS = json.load(f)

SEVERITY_LOOKUP = dict(zip(severity_df["Symptom"], severity_df["weight"]))


def humanize_symptom(s: str) -> str:
    return s.replace("_", " ").strip().title()


SYMPTOM_DISPLAY = {s: humanize_symptom(s) for s in SYMPTOM_LIST}


def parse_list_cell(value):
    """Medications/diets columns are stored as stringified python lists."""
    if pd.isna(value):
        return []
    try:
        parsed = ast.literal_eval(value)
        if isinstance(parsed, list):
            return parsed
    except (ValueError, SyntaxError):
        pass
    return [str(value)]


def get_description(disease: str) -> str:
    row = description_df[description_df["Disease"] == disease]
    if row.empty:
        return "No description available."
    return row.iloc[0]["Description"]


def get_precautions(disease: str):
    row = precautions_df[precautions_df["Disease"] == disease]
    if row.empty:
        return []
    cols = [c for c in precautions_df.columns if c.startswith("Precaution")]
    return [row.iloc[0][c] for c in cols if pd.notna(row.iloc[0][c])]


def get_medications(disease: str):
    row = medications_df[medications_df["Disease"] == disease]
    if row.empty:
        return []
    return parse_list_cell(row.iloc[0]["Medication"])


def get_diets(disease: str):
    row = diets_df[diets_df["Disease"] == disease]
    if row.empty:
        return []
    return parse_list_cell(row.iloc[0]["Diet"])


def get_specialist(disease: str) -> str:
    return SPECIALIST_MAP.get(disease, "General Physician")


def get_hospitals(specialist: str, city: str | None):
    """Return hospitals matching the specialist, optionally filtered by city."""
    specialist_tokens = [s.strip() for s in specialist.split("/")]
    results = []
    cities_to_search = [city] if city and city in HOSPITALS["cities"] else HOSPITALS["cities"].keys()
    for c in cities_to_search:
        for hosp in HOSPITALS["cities"][c]:
            if any(tok in hosp["specialties"] for tok in specialist_tokens):
                entry = dict(hosp)
                entry["city"] = c
                results.append(entry)
    return results


# ---------- Schemas ----------
class SymptomInfo(BaseModel):
    key: str
    label: str
    severity: int = 0


class PredictRequest(BaseModel):
    symptoms: list[str] = Field(..., min_length=1)
    city: str | None = None


class PredictResponse(BaseModel):
    disease: str
    confidence: float
    description: str
    precautions: list[str]
    medications: list[str]
    diets: list[str]
    specialist: str
    hospitals: list[dict]
    matched_symptoms: list[str]
    unmatched_symptoms: list[str]


# ---------- Routes ----------
@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/symptoms", response_model=list[SymptomInfo])
def list_symptoms():
    return [
        SymptomInfo(
            key=s,
            label=SYMPTOM_DISPLAY[s],
            severity=int(SEVERITY_LOOKUP.get(s, 0)),
        )
        for s in SYMPTOM_LIST
    ]


@app.get("/api/cities")
def list_cities():
    return list(HOSPITALS["cities"].keys())


@app.post("/api/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    matched = [s for s in req.symptoms if s in SYMPTOM_LIST]
    unmatched = [s for s in req.symptoms if s not in SYMPTOM_LIST]

    if not matched:
        raise HTTPException(
            status_code=400,
            detail="None of the provided symptoms were recognized. "
            "Fetch /api/symptoms for valid symptom keys.",
        )

    input_vector = pd.DataFrame([[1 if s in matched else 0 for s in SYMPTOM_LIST]], columns=SYMPTOM_LIST)
    probs = model.predict_proba(input_vector)[0]
    top_idx = probs.argmax()
    disease = normalize_disease(label_encoder.inverse_transform([top_idx])[0])
    confidence = float(probs[top_idx])

    specialist = get_specialist(disease)
    hospitals = get_hospitals(specialist, req.city)

    return PredictResponse(
        disease=disease,
        confidence=round(confidence, 4),
        description=get_description(disease),
        precautions=get_precautions(disease),
        medications=get_medications(disease),
        diets=get_diets(disease),
        specialist=specialist,
        hospitals=hospitals,
        matched_symptoms=matched,
        unmatched_symptoms=unmatched,
    )
