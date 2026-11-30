"""Engine C - local TF-IDF + Logistic Regression model from AmadiWoldu/fake-news-detection."""
import asyncio, logging, warnings
import joblib
import config

log = logging.getLogger("factora.ml")
_artifact = None

def load():
    """Load the trained model once (called at application start-up)."""
    global _artifact
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _artifact = joblib.load(config.MODEL_PATH)
        log.info("ML model loaded")
    except Exception as e:
        log.error("ML model failed to load: %s", e); _artifact = None

def _predict(text: str) -> dict:
    pipe = _artifact["pipeline"]
    probs = pipe.predict_proba([text])[0]
    classes = list(pipe.classes_)
    best = max(range(len(classes)), key=lambda i: probs[i])
    m = _artifact.get("metrics", {})
    return {"label": classes[best], "model_score": round(float(probs[best]), 3),
            "held_out_accuracy": round(m["accuracy"], 4) if "accuracy" in m else None}

async def run(text: str) -> dict:
    if _artifact is None:
        return {"status": "unavailable", "detail": "The local model is not loaded."}
    if len(text.split()) < 25:
        return {"status": "skipped", "detail": "Text is too short for the writing-style model (needs about 25+ words)."}
    try:
        r = await asyncio.to_thread(_predict, text)
    except Exception as e:
        log.exception("ml failed"); return {"status": "unavailable", "detail": str(e)}
    r.update(status="ok", detail=(
        f"The writing style resembles '{r['label']}' articles in the training data. This is a style signal, "
        "not a fact-check. The score is a raw model output, not the probability that the story is true."))
    return r
