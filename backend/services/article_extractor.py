"""Fetch a news URL and extract readable text. Blocks private/internal addresses (SSRF)."""
import ipaddress, socket
from urllib.parse import urlparse, urljoin
import httpx
from bs4 import BeautifulSoup
import config

class ExtractionError(Exception): pass

def _check_public(url: str):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ExtractionError("Please enter a valid http(s) link.")
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    except socket.gaierror:
        raise ExtractionError("That website address could not be found.")
    for i in infos:
        if not ipaddress.ip_address(i[4][0]).is_global:
            raise ExtractionError("That address is not allowed.")

async def extract(url: str) -> dict:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; FactoraBot/1.0)", "Accept": "text/html"}
    try:
        async with httpx.AsyncClient(timeout=config.REQUEST_TIMEOUT, follow_redirects=False, headers=headers) as c:
            cur = url
            for _ in range(4):
                _check_public(cur)
                r = await c.get(cur)
                if r.is_redirect and r.headers.get("location"):
                    cur = urljoin(cur, r.headers["location"]); continue
                break
            else:
                raise ExtractionError("Too many redirects.")
            r.raise_for_status()
    except ExtractionError: raise
    except httpx.HTTPStatusError as e:
        raise ExtractionError(f"The website refused the request (HTTP {e.response.status_code}). Try pasting the article text instead.")
    except httpx.HTTPError:
        raise ExtractionError("The article could not be downloaded. Try pasting the text instead.")
    soup = BeautifulSoup(r.text[:2_000_000], "html.parser")
    for t in soup(["script", "style", "nav", "footer", "header", "aside", "form"]): t.decompose()
    og = soup.find("meta", property="og:title")
    title = (og.get("content") if og and og.get("content") else (soup.title.string if soup.title else "")) or ""
    root = soup.find("article") or soup
    body = " ".join(p.get_text(" ", strip=True) for p in root.find_all("p") if len(p.get_text(strip=True)) > 40)
    if len(body) < 200:
        raise ExtractionError("Not enough readable article text was found at that link. Try pasting the text instead.")
    return {"title": title.strip(), "text": body[:8000], "url": cur}
