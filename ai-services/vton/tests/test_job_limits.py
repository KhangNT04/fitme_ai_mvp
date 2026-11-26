from __future__ import annotations

import time
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.job_limits import is_terminal, max_jobs, prepare_job_slot
from app.providers import get_provider, reset_provider


def test_is_terminal_recognizes_status_and_done():
    assert is_terminal({"status": "completed"})
    assert is_terminal({"status": "failed"})
    assert is_terminal({"done": True, "status": "processing"})
    assert not is_terminal({"status": "processing"})
    assert not is_terminal({"done": False})


def test_prepare_job_slot_evicts_oldest_terminal():
    jobs: dict[str, dict] = {
        "old-done": {"done": True},
        "active": {"status": "processing"},
    }
    with patch("app.job_limits.max_jobs", return_value=2):
        assert prepare_job_slot(jobs, "new") is None
    assert "old-done" not in jobs
    assert "new" not in jobs  # caller still inserts


def test_prepare_job_slot_returns_busy_when_only_active():
    jobs: dict[str, dict] = {
        "a": {"status": "processing"},
        "b": {"done": False},
    }
    with patch("app.job_limits.max_jobs", return_value=2):
        busy = prepare_job_slot(jobs, "new")
    assert busy is not None
    assert busy.error_code == "BUSY"
    assert busy.status == "failed"


def test_max_jobs_env(monkeypatch):
    monkeypatch.setenv("VTON_MAX_JOBS", "50")
    assert max_jobs() == 50
    monkeypatch.setenv("VTON_MAX_JOBS", "not-a-number")
    assert max_jobs() == 200


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_MODE", "mock")
    reset_provider()
    from app.main import app

    yield TestClient(app)
    reset_provider()


def test_api_rejects_when_at_capacity(client, monkeypatch):
    monkeypatch.setenv("VTON_MAX_JOBS", "2")
    reset_provider()
    provider = get_provider()
    provider._delay = 30.0

    for _ in range(2):
        response = client.post(
            "/v1/try-on",
            json={
                "person_image_url": "https://example.com/person.jpg",
                "garment_image_url": "https://example.com/shirt.jpg",
                "category": "tops",
            },
        )
        assert response.status_code == 202
        assert response.json()["status"] == "processing"

    busy = client.post(
        "/v1/try-on",
        json={
            "person_image_url": "https://example.com/person.jpg",
            "garment_image_url": "https://example.com/shirt.jpg",
            "category": "tops",
        },
    )
    assert busy.status_code == 202
    body = busy.json()
    assert body["status"] == "failed"
    assert body["error_code"] == "BUSY"


def test_api_evicts_completed_jobs(client, monkeypatch):
    monkeypatch.setenv("VTON_MAX_JOBS", "2")
    reset_provider()
    provider = get_provider()
    with provider._lock:
        provider._jobs.clear()
        provider._jobs["stale-1"] = {"started_at": time.monotonic(), "done": True, "error": None}
        provider._jobs["stale-2"] = {"started_at": time.monotonic(), "done": True, "error": None}

    response = client.post(
        "/v1/try-on",
        json={
            "person_image_url": "https://example.com/person.jpg",
            "garment_image_url": "https://example.com/shirt.jpg",
            "category": "tops",
        },
    )
    assert response.status_code == 202
    assert response.json()["status"] == "processing"
    assert len(provider._jobs) == 2