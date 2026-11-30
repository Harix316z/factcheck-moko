"""Engine B - GDELT DOC 2.0 (related coverage; coverage is NOT proof of truth)."""
import asyncio, logging, re, time
from datetime import datetime
from urllib.parse import urlparse
import httpx
import config

log = logging.getLogger("factora.gdelt")
URL = "https://api.gdeltproject.org/api/v2/doc/doc"
_lock = asyncio.Lock()
_last = 0.0
MIN_GAP = 5.5  # GDELT asks for at most one request every 5 seconds

STOP = set("the and for that with this from have has had was were are been will would about after before into over their there which what when where who whom while than then them they said says say also more most being just like only some such very your you not but can could should may might its our out how why".split())

def make_query(text: str) -> str:
    words = [w for w in re.findall(r"[A-Za-z0-9]{4,}", text) if w.lower() not in STOP]
    seen, keep = set(), []
    for w in words:
        if w.lower() not in seen:
            seen.add(w.lower()); keep.append(w)
    return " ".join(keep[:6])

def _date(s: str) -> str:
    try: return datetime.strptime(s, "%Y%m%dT%H%M%SZ").date().isoformat()
    except Exception: return s or ""

async def _throttled_get(client, params):
    global _last
    async with _lock:
        wait = MIN_GAP - (time.monotonic() - _last)
        if wait > 0: await asyncio.sleep(wait)
        try:
            return await client.get(URL, params=params)
        finally:
            _last = time.monotonic()

async def run(claim_text: str) -> dict:
    q = make_query(claim_text)
    if len(q.replace(" ", "")) < 6:
        return {"status": "skipped", "detail": "Not enough distinctive keywords to search for.", "results": []}
    params = {"query": q, "mode": "ArtList", "format": "json", "maxrecords": 15, "sort": "DateDesc", "timespan": "3months"}
    try:
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT) as client:
            r = await _throttled_get(client, params)
            if r.status_code == 429:
                await asyncio.sleep(MIN_GAP); r = await _throttled_get(client, params)
            r.raise_for_status()
            try: data = r.json()
            except ValueError:
                return {"status": "unavailable", "detail": "GDELT returned a non-JSON reply: " + r.text[:120], "results": []}
    except Exception as e:
        log.warning("gdelt failed: %s", e)
        return {"status": "unavailable", "detail": "GDELT could not be reached (" + type(e).__name__ + ").", "results": []}
    arts, seen = [], set()
    for a in data.get("articles", []):
        if a.get("url") in seen: continue
        seen.add(a.get("url"))
        arts.append({"title": a.get("title"), "domain": a.get("domain") or urlparse(a.get("url", "")).netloc,
                     "url": a.get("url"), "date": _date(a.get("seendate", "")), "language": a.get("language")})
    domains = len({a["domain"] for a in arts})
    return {"status": "ok" if arts else "no_match", "query": q, "domains": domains, "results": arts,
            "detail": f"{len(arts)} related article(s) from {domains} publisher(s)." if arts else "No related articles found in the last 3 months."}
