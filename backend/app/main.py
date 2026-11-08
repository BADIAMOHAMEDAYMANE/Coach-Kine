"""Application FastAPI du backend (contrat C2), lancée par uvicorn.

Local : depuis backend/, uvicorn app.main:app --reload --port 8000 (adresse attendue par le frontend).
En ligne : même application, port 7860 du Space Hugging Face.
Les routes du contrat C2 seront ajoutées ici au fil du Sprint 1 (routers/).
"""

from fastapi import FastAPI

from coach_contracts.conventions import SCHEMA_VERSION

app = FastAPI(title="Coach kiné — API", version=SCHEMA_VERSION)


@app.get("/health", tags=["système"])
def health() -> dict[str, str]:
    """Indique que l'API répond (Docker, Space Hugging Face, frontend)."""
    return {"status": "ok", "schema_version": SCHEMA_VERSION}
