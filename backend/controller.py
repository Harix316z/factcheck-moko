"""Runs all engines independently and in parallel, then builds the report."""
import asyncio, logging
from engines import google_factcheck, evidence_ai, ml_engine
from services import article_extractor
from services.claims import extract_claims, headline_of
from services.result_aggregator import aggregate

log = logging.getLogger("factora.controller")

async def _safe(name, coro):
    try:
        return await coro
    except Exception as e:
        log.exception("%s crashed", name)
        return {"status": "unavailable", "detail": f"{name} failed unexpectedly.", "results": []}

async def verify(text: str | None, url: str | None) -> dict:
    source_url, headline = None, None
    if url:
        art = await article_extractor.extract(url)
        text, headline, source_url = f"{art['title']}. {art['text']}", art["title"] or None, art["url"]
    text = (text or "").strip()
    headline = headline or headline_of(text)
    claims = extract_claims(text)
    main_claim = headline if url else (claims[0] if claims else headline)
    google, evidence, ml = await asyncio.gather(
        _safe("Google Fact Check", google_factcheck.run(claims)),
        _safe("Evidence check", evidence_ai.run(main_claim)),
        _safe("ML engine", ml_engine.run(text)))
    agg = aggregate(google, evidence, ml)
    engines = {"google_factcheck": {k: v for k, v in google.items() if k != "results"},
               "evidence_ai": evidence, "ml": ml}
    return {"headline": headline, "submitted_text": text[:1500], "source_url": source_url, "claims_checked": claims,
            **agg, "engines": engines,
            "unavailable_services": [n for n, e in engines.items() if e.get("status") in ("unavailable", "not_configured")]}
