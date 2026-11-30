"""Evidence-based verdict. No voting, no averaged scores, absence of evidence is never 'fake'."""
MIXED = ("partly", "partially", "half", "mixture", "mixed", "misleading", "out of context", "missing context", "exaggerat", "lacks context", "needs context")
FALSE = ("not true", "not accurate", "false", "fake", "incorrect", "hoax", "fabricated", "untrue", "debunked", "pants on fire", "scam", "no evidence", "wrong", "fabricat", "manipulated")
TRUE = ("true", "correct", "accurate", "legit", "verified", "confirmed", "real")
MIN_RELEVANCE = 0.5

def classify_rating(rating: str) -> str:
    r = (rating or "").lower()
    if any(k in r for k in MIXED): return "mixed"
    if any(k in r for k in FALSE): return "false"
    if any(k in r for k in TRUE): return "true"
    return "unknown"

META = {"AUTHENTIC": "Supported by credible fact-checks.", "FAKE": "Fact-checkers contradict this claim.",
        "MISLEADING": "Some truth, but important context is missing.", "UNVERIFIED": "Not enough reliable evidence to decide."}

def aggregate(google: dict, gdelt: dict, ml: dict, fever: dict) -> dict:
    matched, other = [], []
    for fc in google.get("results", []):
        fc = dict(fc, verdict=classify_rating(fc.get("rating")))
        (matched if fc["relevance"] >= MIN_RELEVANCE else other).append(fc)
    n = {k: sum(1 for f in matched if f["verdict"] == k) for k in ("true", "false", "mixed", "unknown")}
    reasons, verdict = [], "UNVERIFIED"
    if not matched:
        reasons.append("No existing fact-check closely matches this claim. That is not evidence that it is false.")
        if google.get("status") in ("unavailable", "not_configured"):
            reasons.append("The fact-check service was unavailable, so this result is weaker than usual.")
        summary = "We could not find reliable evidence either way. Treat this as unconfirmed until a trusted source reports it."
    elif n["true"] and n["false"]:
        summary = "Fact-checkers disagree about this claim, so we cannot give a firm verdict. Read the reviews below."
        reasons.append("Some reviews rate the claim true and others rate it false.")
    elif n["false"] and n["mixed"]:
        verdict = "MISLEADING"; summary = "Fact-checkers found problems with this claim, and some reviews say it is only partly accurate."
    elif n["false"]:
        verdict = "FAKE"; summary = "Independent fact-checkers have rated this claim as false."
        reasons.append(f"{n['false']} matching fact-check review(s) rate it false.")
    elif n["mixed"]:
        verdict = "MISLEADING"; summary = "Fact-checkers say this claim contains some truth but leaves out or distorts important context."
    elif n["true"]:
        verdict = "AUTHENTIC"; summary = "Independent fact-checkers have rated this claim as true or accurate."
        reasons.append(f"{n['true']} matching fact-check review(s) support it.")
    else:
        summary = "Fact-checks exist on a similar topic, but their ratings do not clearly confirm or deny this claim."
    # secondary signals: explained, never used to flip the verdict
    if gdelt.get("status") == "ok":
        reasons.append(f"Related coverage found from {gdelt.get('domains', 0)} publisher(s). Coverage alone does not prove a story is true.")
    if ml.get("status") == "ok":
        if verdict == "AUTHENTIC" and ml["label"] == "fake":
            reasons.append("The writing-style model leans 'fake', which disagrees with the fact-checks. Fact-checks carry more weight.")
        elif verdict == "FAKE" and ml["label"] == "real":
            reasons.append("The writing-style model leans 'real', which disagrees with the fact-checks. Fact-checks carry more weight.")
        elif not matched and ml["label"] == "fake":
            reasons.append("The writing style resembles fake articles in the training data. This is a weak hint only.")
    return {"verdict": verdict, "verdict_note": META[verdict], "summary": summary, "reasons": reasons,
            "supporting": [f for f in matched if f["verdict"] == "true"],
            "contradicting": [f for f in matched if f["verdict"] in ("false", "mixed")],
            "fact_checks": matched, "other_fact_checks": other[:5]}
