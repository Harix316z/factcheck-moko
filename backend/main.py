import logging, re, time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from urllib.parse import urlparse
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator, model_validator
import config, controller
from database import db
from engines import ml_engine
from services.article_extractor import ExtractionError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

@asynccontextmanager
async def lifespan(app):
    db.init(); ml_engine.load(); yield

app = FastAPI(title="Factora API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.ALLOWED_ORIGINS, allow_methods=["GET", "POST", "DELETE"],
                   allow_headers=["Content-Type", "X-Client-Id"])

_hits: dict[str, deque] = defaultdict(deque)
def rate_limit(request: Request):
    ip = (request.headers.get("x-forwarded-for") or request.client.host or "?").split(",")[0].strip()
    now, q = time.time(), _hits[ip]
    while q and now - q[0] > 60: q.popleft()
    if len(q) >= config.RATE_LIMIT_PER_MINUTE:
        raise HTTPException(429, "Too many requests. Please wait a minute and try again.")
    q.append(now)

def client_id(x: str | None) -> str:
    if not x or not re.fullmatch(r"[A-Za-z0-9-]{8,64}", x):
        raise HTTPException(400, "Missing or invalid X-Client-Id header.")
    return x

class VerifyRequest(BaseModel):
    text: str | None = None
    url: str | None = None
    @field_validator("text")
    @classmethod
    def _t(cls, v): return v.strip() if v else None
    @field_validator("url")
    @classmethod
    def _u(cls, v):
        if not v or not v.strip(): return None
        p = urlparse(v.strip())
        if p.scheme not in ("http", "https") or not p.netloc or "." not in p.netloc:
            raise ValueError("Please enter a valid link starting with http:// or https://")
        return v.strip()
    @model_validator(mode="after")
    def _either(self):
        if not self.text and not self.url: raise ValueError("Paste some news text or enter a link.")
        if self.text and len(self.text) < 15: raise ValueError("Please enter at least a full headline (15+ characters).")
        if self.text and len(self.text) > 10000: raise ValueError("Text is too long (max 10,000 characters).")
        return self

@app.get("/api/health")
def health(): return {"status": "ok", "google_key_configured": bool(config.GOOGLE_FACTCHECK_API_KEY)}

@app.post("/api/verify")
async def verify(body: VerifyRequest, request: Request, x_client_id: str | None = Header(None)):
    cid = client_id(x_client_id); rate_limit(request)
    try:
        report = await controller.verify(None if body.url else body.text, body.url)
    except ExtractionError as e:
        raise HTTPException(422, str(e))
    db.save(cid, report)
    return report

@app.get("/api/history")
def history(x_client_id: str | None = Header(None)): return db.list_reports(client_id(x_client_id))

@app.get("/api/history/{rid}")
def one(rid: str, x_client_id: str | None = Header(None)):
    r = db.get(client_id(x_client_id), rid)
    if not r: raise HTTPException(404, "Report not found.")
    return r

@app.delete("/api/history")
def clear(x_client_id: str | None = Header(None)): return {"deleted": db.clear(client_id(x_client_id))}

@app.exception_handler(Exception)
async def boom(request, exc):
    logging.getLogger("factora").exception("unhandled")
    return JSONResponse({"detail": "Something went wrong on our side. Please try again."}, status_code=500)
