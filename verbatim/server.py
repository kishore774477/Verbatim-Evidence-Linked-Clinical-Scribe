from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pathlib import Path

from .alignment import best_support, DEFAULT_THRESHOLD
from .evaluate import sweep
from .note_generator import generate_note
from .transcripts import CASES_BY_ID

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"


def create_app(precompute: bool = True) -> FastAPI:
    app = FastAPI(title="Verbatim")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    state = {}
    if precompute:
        state["sweep"] = sweep()

    @app.get("/api/meta")
    def meta():
        return {
            "name": "Verbatim",
            "cases": [{"case_id": c.case_id, "title": c.title, "n_utterances": len(c.utterances)} for c in CASES_BY_ID.values()],
            "default_threshold": DEFAULT_THRESHOLD,
        }

    @app.get("/api/case/{case_id}")
    def get_case(case_id: str, n_hallucinations: int = 0, seed: int = 0, threshold: float = DEFAULT_THRESHOLD):
        if case_id not in CASES_BY_ID:
            raise HTTPException(404, "unknown case")
        transcript = CASES_BY_ID[case_id]
        note = generate_note(case_id, n_hallucinations=n_hallucinations, seed=seed)

        sentences = []
        for s in note.sentences:
            support = best_support(s.text, transcript.utterances, threshold=threshold)
            sentences.append({
                "section": s.section,
                "text": s.text,
                "is_faithful_ground_truth": s.is_faithful,
                "best_utterance_idx": support.best_utterance_idx,
                "score": support.score,
                "supported": support.supported,
            })

        return {
            "case_id": case_id,
            "title": transcript.title,
            "threshold": threshold,
            "utterances": [
                {"idx": u.idx, "speaker": u.speaker, "text": u.text, "start": u.start, "end": u.end}
                for u in transcript.utterances
            ],
            "note": sentences,
        }

    @app.get("/api/sweep")
    def get_sweep():
        if "sweep" not in state:
            state["sweep"] = sweep()
        return state["sweep"]

    if WEB_DIR.exists():
        app.mount("/web", StaticFiles(directory=str(WEB_DIR)), name="web")

        @app.get("/")
        def index():
            return RedirectResponse(url="/web/index.html")

    return app


app = create_app()
