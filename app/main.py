import hashlib
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy.orm import Session
from .db import get_db
from .gateway_stub import MODEL_NAME, ModelGateway, fallback_draft
from .guard import ContentRejected, check_contact, check_content
from .models import PrefillLog
from .ratelimit import limiter
from .schemas import PrefillRequest, PrefillResponse

app = FastAPI(title="Member resource prefill")
gateway: ModelGateway = ModelGateway()
ORG_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")
SITE_ID = uuid.UUID("00000000-0000-4000-8000-000000000002")

def authenticated_member(x_mini_user_id: str = Header(...), x_mini_user_role: str = Header("member")) -> uuid.UUID:
    try:
        user_id = uuid.UUID(x_mini_user_id)
    except ValueError as exc:
        raise HTTPException(401, "invalid member identity") from exc
    if x_mini_user_role != "member":
        raise HTTPException(403, "member role required")
    return user_id

@app.post("/api/mini/resources/prefill", response_model=PrefillResponse)
def prefill(payload: PrefillRequest, user_id: uuid.UUID = Depends(authenticated_member), db: Session = Depends(get_db)):
    try:
        check_contact(payload.text)
        check_content(payload.text)
    except ContentRejected as exc:
        raise HTTPException(422, exc.code) from exc
    if not limiter.allow(str(user_id)):
        raise HTTPException(429, "rate limit exceeded")

    started = time.monotonic()
    degraded = False
    try:
        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(gateway.prefill, payload.text, timeout_seconds=8.0)
        try:
            result = future.result(timeout=8.0)
        finally:
            executor.shutdown(wait=False, cancel_futures=True)
        draft, confidence, missing, tokens = result.draft, result.confidence, result.missing_fields, result.token_count
    except Exception:
        degraded = True
        fallback = fallback_draft(payload.text)
        draft, confidence, missing, tokens = fallback["draft"], fallback["confidence"], fallback["missing_fields"], 0
    log = PrefillLog(org_id=ORG_ID, site_id=SITE_ID, mini_user_id=user_id,
        input_text_sha256=hashlib.sha256(payload.text.encode("utf-8")).hexdigest(),
        model_name=MODEL_NAME, elapsed_ms=int((time.monotonic() - started) * 1000),
        token_count=tokens, degraded=degraded, adopted=None, created_by=user_id)
    db.add(log)
    db.commit()
    db.refresh(log)
    return PrefillResponse(draft=draft, confidence=confidence, missing_fields=missing,
        degraded=degraded, prefill_log_id=str(log.id))
