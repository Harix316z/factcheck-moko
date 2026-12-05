"""Evidence-based verdict. ANY one proper source can verify or refute; sources that disagree give UNVERIFIED.
Proper = a closely matching fact-check review, or Wikipedia text with an exact quote that was verified by our code.
Absence of evidence is never 'fake'. No voting, no averaged scores."""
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

META = {"AUTHENTIC": "Supported by credible evidence.", "FAKE": "Evidence contradicts this claim.",
        "MISLEADING": "Some truth, but important context is missing.", "UNVERIFIED": "Not enough reliable evidence to decide."}

def aggregate(google: dict, evidence: dict, ml: dict) -> dict:
    matched, other = [], []
    for fc in google.get("results", []):
        fc = dict(fc, kind="factcheck", verdict=classify_rating(fc.get("rating")))
        (matched if fc["relevance"] >= MIN_RELEVANCE else other).append(fc)
    n = {k: sum(1 for f in matched if f["verdict"] == k) for k in ("true", "false", "mixed")}

    ev_item, ev_label = None, evidence.get("label") if evidence.get("status") == "ok" else None
    if ev_label in ("SUPPORTED", "REFUTED"):
        ev_item = {"kind": "evidence", "source": "Wikipedia (read by Gemini)", "label": ev_label, "title": evidence.get("source_title"),
                   "url": evidence.get("source_url"), "quote": evidence.get("quote"), "reason": evidence.get("reason")}
    support = n["true"] + (1 if ev_label == "SUPPORTED" else 0)
    contra = n["false"] + (1 if ev_label == "REFUTED" else 0)
    mixed = n["mixed"]
    who = []
    if n["true"] + n["false"] + mixed: who.append("fact-checkers")
    if ev_item: who.append("Wikipedia text")
    by = " and ".join(who)

    reasons = []
    if support and contra:
        verdict = "UNVERIFIED"; summary = "Our sources disagree about this claim, so we cannot give a firm verdict. Read the evidence below."
        reasons.append("At least one source supports the claim and at least one contradicts it.")
    elif contra and mixed:
        verdict = "MISLEADING"; summary = "Evidence found problems with this claim, and some reviews say it is only partly accurate."
    elif contra:
        verdict = "FAKE"; summary = f"Evidence from {by} contradicts this claim."
    elif mixed:
        verdict = "MISLEADING"; summary = "Fact-checkers say this claim contains some truth but leaves out or distorts important context."
    elif support:
        verdict = "AUTHENTIC"; summary = f"Evidence from {by} supports this claim."
    else:
        verdict = "UNVERIFIED"
        summary = "We could not find reliable evidence either way. Treat this as unconfirmed until a trusted source reports it."
        reasons.append("No close fact-check match and no clear Wikipedia evidence. That is not evidence that it is false.")
        if google.get("status") in ("unavailable", "not_configured") and evidence.get("status") in ("unavailable", "not_configured", None):
            reasons.append("Our evidence services were unavailable, so this result is weaker than usual.")
    if ev_item and not (n["true"] + n["false"] + mixed):
        reasons.append("This result rests on Wikipedia text only, not on a professional fact-check. Please confirm with a trusted source.")
    if ml.get("status") == "ok":
        if verdict == "AUTHENTIC" and ml["label"] == "fake":
            reasons.append("The writing-style model leans 'fake', which disagrees with the evidence. The evidence carries more weight.")
        elif verdict == "FAKE" and ml["label"] == "real":
            reasons.append("The writing-style model leans 'real', which disagrees with the evidence. The evidence carries more weight.")
        elif verdict == "UNVERIFIED" and ml["label"] == "fake":
            reasons.append("The writing style resembles fake articles in the training data. This is a weak hint only.")
    fc_true = [f for f in matched if f["verdict"] == "true"]
    fc_bad = [f for f in matched if f["verdict"] in ("false", "mixed")]
    return {"verdict": verdict, "verdict_note": META[verdict], "summary": summary, "reasons": reasons,
            "supporting": fc_true + ([ev_item] if ev_label == "SUPPORTED" else []),
            "contradicting": fc_bad + ([ev_item] if ev_label == "REFUTED" else []),
            "fact_checks": matched, "other_fact_checks": other[:5]}
