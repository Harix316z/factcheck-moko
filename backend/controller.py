"""Runs all engines independently and in parallel, then builds the report."""
import asyncio, logging
from engines import google_factcheck, gdelt, ml_engine, fever_engine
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
    gd_query = claims[0] if claims else headline
    google, gd, ml, fever = await asyncio.gather(
        _safe("Google Fact Check", google_factcheck.run(claims)),
        _safe("GDELT", gdelt.run(headline + " " + gd_query if url else gd_query)),
        _safe("ML engine", ml_engine.run(text)),
        _safe("FEVER", fever_engine.run(claims)))
    agg = aggregate(google, gd, ml, fever)
    engines = {"google_factcheck": {k: v for k, v in google.items() if k != "results"},
               "gdelt": {k: v for k, v in gd.items() if k != "results"}, "ml": ml, "fever": fever}
    return {"headline": headline, "submitted_text": text[:1500], "source_url": source_url, "claims_checked": claims,
            **agg, "related_articles": gd.get("results", []), "engines": engines,
            "unavailable_services": [n for n, e in engines.items() if e.get("status") in ("unavailable", "not_configured")]}
