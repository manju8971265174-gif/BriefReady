"""Covers the test scenarios in section 10 of the proposal.  Run: python -m pytest"""
import json

import pytest

from app import create_app
from backend import ai_service
from backend.config import Config
from backend.validator import find_evidence, validate

SAMPLE = ("I need an e-commerce website with a modern design. Users should be able to buy "
          "products. Make it secure and complete it soon.")
OWNER = {"X-Owner-Token": "a" * 32}


@pytest.fixture
def make_client(tmp_path):
    def build(**overrides):
        settings = {"GEMINI_API_KEY": "", "DATABASE_PATH": str(tmp_path / "t.db"),
                    "RATE_LIMIT_PER_MINUTE": 100, **overrides}
        return create_app(type("TestConfig", (Config,), settings)).test_client()
    return build


class FakeResponse:
    def __init__(self, status, data=None):
        self.status_code, self.text = status, ""
        self._data = data

    def json(self):
        return {"candidates": [{"content": {"parts": [{"text": self._data}]}}]}


def good_answer():
    return json.dumps({
        "project_title": "Shop", "summary": "An online shop.",
        "confirmed": [{"text": "Online shop", "evidence": "e-commerce website"},
                      {"text": "Blockchain", "evidence": "use blockchain"}],
        "unclear": [{"text": "Design", "evidence": "modern design", "why": "vague"}],
        "missing": [{"text": "Budget", "why": "not stated"}],
        "contradictions": [], "questions": ["Budget?"], "deliverables": ["Designs"],
    })


def test_sample_request_complete_flow(make_client):
    data = make_client().post("/api/analyze", json={"text": SAMPLE}).get_json()
    brief = data["brief"]
    assert data["engine"] == "offline-rules"
    assert any("e-commerce" in i["text"] for i in brief["confirmed"])
    assert {"secure", "soon", "modern"} <= {i["text"].split('"')[1] for i in brief["unclear"]}
    assert {"Budget", "Exact deadline", "Payment method"} <= {i["text"] for i in brief["missing"]}


def test_stated_budget_and_deadline_are_not_missing(make_client):
    text = "We need an Android app. Budget is ₹40,000 and we want it within 6 weeks."
    brief = make_client().post("/api/analyze", json={"text": text}).get_json()["brief"]
    missing = {i["text"] for i in brief["missing"]}
    assert "Budget" not in missing and "Exact deadline" not in missing


def test_contradiction_is_highlighted(make_client):
    text = "I want a website with no login. Customers must register before viewing."
    brief = make_client().post("/api/analyze", json={"text": text}).get_json()["brief"]
    assert brief["contradictions"]


@pytest.mark.parametrize("body", [{}, {"text": ""}, {"text": "   "}, {"text": "1234567890123"},
                                  {"text": 5}, {"text": "x" * 9000}, []])
def test_invalid_input_never_calls_ai(make_client, monkeypatch, body):
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **k: pytest.fail("AI was called"))
    response = make_client(GEMINI_API_KEY="key").post("/api/analyze", json=body)
    assert response.status_code == 400 and response.get_json()["error"]


def test_ai_answer_and_invented_evidence(make_client, monkeypatch):
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **k: FakeResponse(200, good_answer()))
    data = make_client(GEMINI_API_KEY="key").post("/api/analyze", json={"text": SAMPLE}).get_json()
    brief = data["brief"]
    assert [i["text"] for i in brief["confirmed"]] == ["Online shop"]
    moved = [i for i in brief["unclear"] if i["text"] == "Blockchain"]
    assert moved and moved[0]["evidence"] == ""


@pytest.mark.parametrize("answer", ["not json", "[]", "{}"])
def test_malformed_ai_answer_is_an_error(make_client, monkeypatch, answer):
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **k: FakeResponse(200, answer))
    response = make_client(GEMINI_API_KEY="key").post("/api/analyze", json={"text": SAMPLE})
    assert response.status_code == 502 and "brief" not in response.get_json()


def test_retired_model_falls_back_to_the_next(make_client, monkeypatch):
    def post(url, **kwargs):
        return FakeResponse(404) if "gemini-3.8-flash" in url else FakeResponse(200, good_answer())
    monkeypatch.setattr(ai_service.requests, "post", post)
    data = make_client(GEMINI_API_KEY="key").post("/api/analyze", json={"text": SAMPLE}).get_json()
    assert data["engine"] == "gemini-3.6-flash"


def test_bad_key_and_network_failure(make_client, monkeypatch):
    monkeypatch.setattr(ai_service.requests, "post", lambda *a, **k: FakeResponse(403))
    client = make_client(GEMINI_API_KEY="key")
    response = client.post("/api/analyze", json={"text": SAMPLE})
    assert response.status_code == 502 and response.get_json()["can_use_demo"]

    def offline(*a, **k):
        raise ai_service.requests.ConnectionError()
    monkeypatch.setattr(ai_service.requests, "post", offline)
    assert client.post("/api/analyze", json={"text": SAMPLE}).status_code == 502
    demo = client.post("/api/analyze", json={"text": SAMPLE, "demo": True}).get_json()
    assert demo["engine"] == "offline-rules"


def test_evidence_matching():
    assert find_evidence("Make it   SECURE\nplease", "it secure please") == "it   SECURE\nplease"
    assert find_evidence("We are happy", "app") == ""
    assert find_evidence("Client\u2019s shop", "client's shop") == "Client\u2019s shop"


def test_save_list_open_delete_is_private(make_client):
    client = make_client()
    brief = validate(json.loads(good_answer()), SAMPLE)
    new_id = client.post("/api/briefs", json={"brief": brief}, headers=OWNER).get_json()["id"]
    assert len(client.get("/api/briefs", headers=OWNER).get_json()["briefs"]) == 1
    stranger = {"X-Owner-Token": "b" * 32}
    assert client.get("/api/briefs", headers=stranger).get_json()["briefs"] == []
    assert client.get(f"/api/briefs/{new_id}", headers=stranger).status_code == 404
    assert client.get(f"/api/briefs/{new_id}", headers=OWNER).status_code == 200
    assert client.delete(f"/api/briefs/{new_id}", headers=OWNER).status_code == 200


def test_rate_limit_and_pages(make_client):
    client = make_client(RATE_LIMIT_PER_MINUTE=1)
    assert client.post("/api/analyze", json={"text": SAMPLE}).status_code == 200
    assert client.post("/api/analyze", json={"text": SAMPLE}).status_code == 429
    for path in ("/", "/sw.js", "/static/app.js", "/static/styles.css", "/api/health"):
        assert client.get(path).status_code == 200
    assert client.get("/static/../.env").status_code == 404
