"""Engine A - Google Fact Check Tools API (existing fact-checks only)."""
import asyncio, logging, re
import httpx
import config

log = logging.getLogger("factora.google")
URL = "https://factchecktools.googleapis.com/v1alpha1/claims:search"
_WORD = re.compile(r"[a-z0-9]{3,}")

def _tokens(s: str) -> set[str]:
    return set(_WORD.findall(s.lower()))

def _overlap(found_claim: str, query: str) -> float:
    a, b = _tokens(found_claim), _tokens(query)
    return len(a & b) / len(a) if a else 0.0

async def _one(client: httpx.AsyncClient, query: str) -> list[dict]:
    r = await client.get(URL, params={"query": query, "key": config.GOOGLE_FACTCHECK_API_KEY,
                                      "pageSize": 8, "languageCode": "en"})
    r.raise_for_status()
    out = []
    for c in r.json().get("claims", []):
        for rev in c.get("claimReview", []):
            pub = rev.get("publisher") or {}
            out.append({
                "claim": c.get("text", ""), "claimant": c.get("claimant"),
                "publisher": pub.get("name") or pub.get("site"),
                "rating": rev.get("textualRating", ""), "title": rev.get("title"),
                "date": (rev.get("reviewDate") or c.get("claimDate") or "")[:10],
                "url": rev.get("url"),
                "relevance": round(_overlap(c.get("text", ""), query), 2),
            })
    return out

async def run(queries: list[str]) -> dict:
    if not config.GOOGLE_FACTCHECK_API_KEY:
        return {"status": "not_configured", "detail": "GOOGLE_FACTCHECK_API_KEY is not set on the server.", "results": []}
    try:
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT) as client:
            batches = await asyncio.gather(*[_one(client, q) for q in queries], return_exceptions=True)
    except Exception as e:
        log.exception("google failed")
        return {"status": "unavailable", "detail": str(e), "results": []}
    results, errors, seen = [], [], set()
    for b in batches:
        if isinstance(b, Exception):
            errors.append(type(b).__name__); continue
        for x in b:
            if x["url"] not in seen:
                seen.add(x["url"]); results.append(x)
    if errors and not results and len(errors) == len(batches):
        log.warning("google errors: %s", errors)
        return {"status": "unavailable", "detail": "Google Fact Check could not be reached or rejected the request.", "results": []}
    results.sort(key=lambda x: -x["relevance"])
    return {"status": "ok" if results else "no_match",
            "detail": f"{len(results)} fact-check review(s) found." if results else "No existing fact-check matched. This does not mean the claim is fake.",
            "results": results[:10]}
