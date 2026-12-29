"""API FastAPI : POST /analyze (fichier audio) -> résultats JSON. Lancer : uvicorn app.api:app"""
import tempfile
from functools import lru_cache
from pathlib import Path

import soundfile as sf
from fastapi import FastAPI, HTTPException, UploadFile

from app.notebook_pipeline import analyze_file, load_pipeline

app = FastAPI(title="VoiceMind AI")
get_pipeline = lru_cache(maxsize=1)(load_pipeline)     # chargé une seule fois, au premier appel


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze")
def analyze(file: UploadFile):
    """Reçoit un fichier audio (wav, flac) et retourne l'analyse complète de l'appel."""
    name = Path(file.filename or "appel.wav")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"appel{name.suffix}"
        path.write_bytes(file.file.read())
        try:
            sf.info(str(path))
        except sf.LibsndfileError:
            raise HTTPException(400, "fichier audio illisible (formats acceptés : wav, flac)")
        return analyze_file(get_pipeline(), path, call_id=name.stem)
