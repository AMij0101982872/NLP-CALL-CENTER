"""API FastAPI : POST /analyze (fichier audio) -> résultats JSON. Lancer : uvicorn app.api:app --reload"""
from fastapi import FastAPI, UploadFile

app = FastAPI(title="VoiceMind AI")


@app.post("/analyze")
async def analyze(file: UploadFile):
    # TODO : sauvegarder le fichier puis appeler analyze_call (notebooks/05_integration/05_1_pipeline.ipynb)
    return {"status": "à implémenter"}
