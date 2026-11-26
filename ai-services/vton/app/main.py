from __future__ import annotations

import hmac
import os
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.category_mapper import is_supported, normalize_category
from app.composite import ensure_output_dir
from app.providers import get_provider
from app.providers.mock import new_job_id
from app.sequence import SequenceGarment, sequence_runner
from app.url_safety import UnsafeUrlError, check_url

def _init_sentry() -> None:
    dsn = os.getenv("VTON_SENTRY_DSN", "").strip()
    if not dsn:
        return
    import sentry_sdk

    environment = os.getenv("VTON_SENTRY_ENVIRONMENT", "").strip() or None
    # sentry-sdk 3.x dropped send_default_pii; keep init kwargs minimal for prod image.
    sentry_sdk.init(dsn=dsn, environment=environment)


_init_sentry()

AI_MODE = os.getenv("AI_MODE", "mock")
_HF_FALLBACK_COMPOSITE = os.getenv("HF_FALLBACK_COMPOSITE", "true").strip().lower() in {
    "1",
    "true",
    "yes",
}

app = FastAPI(title="FitMe AI VTON", version="1.0.0")

# Health checks and rendered outputs (unguessable file names shown to end users) stay public.
_PUBLIC_PATHS = ("/health",)
_PUBLIC_PREFIXES = ("/outputs/",)


@app.middleware("http")
async def require_internal_token(request: Request, call_next):
    """When VTON_INTERNAL_TOKEN is set, only callers presenting it (the FitMe backend) may use the API."""
    expected = os.getenv("VTON_INTERNAL_TOKEN", "").strip()
    path = request.url.path
    if expected and path not in _PUBLIC_PATHS and not path.startswith(_PUBLIC_PREFIXES):
        supplied = request.headers.get("x-internal-token", "")
        if not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
            return JSONResponse(
                status_code=401,
                content={"error_code": "UNAUTHORIZED", "error_message": "Missing or invalid internal token"},
            )
    return await call_next(request)


_output_dir = ensure_output_dir()
app.mount("/outputs", StaticFiles(directory=str(_output_dir)), name="outputs")


class GarmentInput(BaseModel):
    garment_image_url: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    garment_description: str | None = Field(default=None, max_length=200)


class TryOnRequest(BaseModel):
    person_image_url: str = Field(..., min_length=1)
    mode: str = Field(default="balanced")
    # Legacy single-garment shape (still supported, and what every provider
    # ultimately receives per call — see docs/FASHN_VTON_INTEGRATION.md §1).
    garment_image_url: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, min_length=1)
    garment_description: str | None = Field(default=None, max_length=200)
    # Optional multi-item shape: when the caller wants a full outfit
    # (e.g. top + bottom) rendered on one person photo, it sends every
    # garment here. FASHN (and every other provider wired in this service)
    # still only accepts one garment per underlying call, so these are
    # applied sequentially — see app.sequence.SequentialVtonRunner.
    garments: list[GarmentInput] | None = Field(default=None)


class TryOnJobResponse(BaseModel):
    job_id: str
    status: str
    output_image_url: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    fallback_mode: str | None = None
    # Multi-garment sequential jobs only — lets the caller show step-aware
    # progress (e.g. "Đang mặc áo... (1/2)") instead of one opaque spinner.
    step: int | None = None
    total_steps: int | None = None
    current_category: str | None = None


@app.get("/health")
def health() -> dict[str, str | bool]:
    from app.providers.fashn_api import is_fashn_configured
    from app.providers.replicate_idmvton import is_replicate_configured

    return {
        "status": "ok",
        "mode": AI_MODE,
        "hf_fallback_composite": _HF_FALLBACK_COMPOSITE,
        "provider_chain": os.getenv("VTON_PROVIDER_CHAIN", "hf,replicate,composite"),
        "replicate_configured": is_replicate_configured(),
        "fashn_api_configured": is_fashn_configured(),
    }


@app.get("/v1/provider/credits")
def provider_credits() -> JSONResponse:
    from app.providers.fashn_api import FashnCreditsError, fetch_credits

    try:
        return JSONResponse({"provider": "fashn", "configured": True, **fetch_credits()})
    except FashnCreditsError as exc:
        status_code = 200 if exc.code == "NOT_CONFIGURED" else 502
        return JSONResponse(
            status_code=status_code,
            content={
                "provider": "fashn",
                "configured": exc.code != "NOT_CONFIGURED",
                "error_code": exc.code,
                "error_message": exc.message,
            },
        )


def _resolve_garments(body: TryOnRequest) -> list[GarmentInput]:
    if body.garments:
        return body.garments
    if not body.garment_image_url or not body.category:
        raise HTTPException(
            status_code=422,
            detail={
                "error_code": "INVALID_IMAGE",
                "error_message": "garment_image_url and category are required when garments is omitted",
            },
        )
    return [
        GarmentInput(
            garment_image_url=body.garment_image_url,
            category=body.category,
            garment_description=body.garment_description,
        )
    ]


def _require_safe_urls(person_image_url: str, garments: list[GarmentInput]) -> None:
    """Rejects any image URL this service (or a provider SDK it drives) must not fetch."""
    if os.getenv("AI_MODE", "mock").strip().lower() == "mock":
        return
    labelled = [("person", person_image_url)] + [("garment", g.garment_image_url) for g in garments]
    for label, url in labelled:
        if url.startswith("data:image/"):
            continue
        try:
            check_url(url, label)
        except UnsafeUrlError as exc:
            raise HTTPException(
                status_code=422,
                detail={"error_code": "INVALID_IMAGE", "error_message": str(exc)},
            ) from exc


@app.post("/v1/try-on", status_code=202, response_model=TryOnJobResponse)
def submit_try_on(body: TryOnRequest) -> TryOnJobResponse:
    garments = _resolve_garments(body)
    _require_safe_urls(body.person_image_url, garments)

    normalized_garments: list[SequenceGarment] = []
    for garment in garments:
        normalized = normalize_category(garment.category)
        if not is_supported(normalized):
            raise HTTPException(
                status_code=422,
                detail={
                    "error_code": "UNSUPPORTED_CATEGORY",
                    "error_message": f"Category not supported: {garment.category}",
                },
            )
        normalized_garments.append(
            SequenceGarment(
                category=normalized,
                garment_image_url=garment.garment_image_url,
                garment_description=garment.garment_description,
            )
        )

    job_id = new_job_id()

    if len(normalized_garments) == 1:
        provider = get_provider()
        garment = normalized_garments[0]
        result = provider.submit(
            job_id=job_id,
            person_image_url=body.person_image_url,
            garment_image_url=garment.garment_image_url,
            category=garment.category,
            garment_description=garment.garment_description,
        )
        if result.status == "failed":
            return TryOnJobResponse(
                job_id=job_id,
                status="failed",
                error_code=result.error_code,
                error_message=result.error_message,
            )
        return TryOnJobResponse(job_id=job_id, status="processing")

    # Multiple garments: chain single-garment calls sequentially (top → bottom
    # → ...), feeding each step's output back in as the next person photo.
    seq_busy = sequence_runner.submit(job_id, body.person_image_url, normalized_garments)
    if seq_busy is not None:
        return TryOnJobResponse(
            job_id=job_id,
            status="failed",
            error_code=seq_busy.error_code,
            error_message=seq_busy.error_message,
        )
    return TryOnJobResponse(job_id=job_id, status="processing")


@app.get("/v1/try-on/{job_id}", response_model=TryOnJobResponse)
def poll_try_on(job_id: uuid.UUID) -> TryOnJobResponse:
    job_id_str = str(job_id)
    if sequence_runner.has(job_id_str):
        result = sequence_runner.poll(job_id_str)
    else:
        provider = get_provider()
        result = provider.poll(job_id_str)
    return TryOnJobResponse(
        job_id=job_id_str,
        status=result.status,
        output_image_url=result.output_image_url,
        error_code=result.error_code,
        error_message=result.error_message,
        fallback_mode=result.fallback_mode,
        step=result.step,
        total_steps=result.total_steps,
        current_category=result.current_category,
    )
