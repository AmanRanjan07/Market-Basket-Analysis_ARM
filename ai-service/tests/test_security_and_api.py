import hmac
import importlib
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

import main as ai_main
from recommend import GroceryRecommender
from assistant import GroceryAssistant


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_INTERNAL_KEY", "test_internal_secret_value_012345")
    monkeypatch.setenv("ALLOW_LEGACY_PICKLE_LOAD", "false")
    return TestClient(ai_main.app)


def test_required_modules_importable():
    for mod in ["fastapi", "uvicorn", "pydantic", "pandas", "numpy", "dotenv", "httpx", "langchain_core"]:
        assert importlib.import_module(mod) is not None


def test_health_endpoint_minimal(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "UP"
    assert body["service"] == "BasketIQ AI Service"
    assert body["model_loaded"] is False
    assert "AI_INTERNAL_KEY" not in str(body)


@pytest.mark.parametrize(
    "method,path,payload",
    [
        ("GET", "/recommend/1", None),
        ("POST", "/recommendations/cart", {"cartProductIds": [1, 2], "limit": 3}),
        ("GET", "/recommendations/product?product_id=1&limit=3", None),
        ("POST", "/chat", {"message": "hello"}),
        ("POST", "/meal-to-cart/plan", {"dishName": "Dal Tadka", "servings": 2}),
        ("GET", "/model/info", None),
    ],
)
def test_protected_endpoints_reject_missing_blank_invalid_secret(client, method, path, payload):
    # Missing header -> 401
    r_missing = client.request(method, path, json=payload)
    assert r_missing.status_code == 401

    # Blank / whitespace header -> 401
    r_blank = client.request(method, path, json=payload, headers={"X-Internal-Secret": "   "})
    assert r_blank.status_code == 401

    # Wrong header -> 401
    r_wrong = client.request(method, path, json=payload, headers={"X-Internal-Secret": "wrong-secret"})
    assert r_wrong.status_code == 401


def test_protected_endpoint_fails_closed_when_server_secret_unconfigured(monkeypatch):
    monkeypatch.setenv("AI_INTERNAL_KEY", "")
    tc = TestClient(ai_main.app)
    resp = tc.post(
        "/recommendations/cart",
        json={"cartProductIds": [1], "limit": 3},
        headers={"X-Internal-Secret": "anything"},
    )
    assert resp.status_code == 503


def test_protected_endpoint_rejects_known_placeholder_secret(monkeypatch):
    monkeypatch.setenv("AI_INTERNAL_KEY", "smart_grocery_internal_secret_token_987654321")
    tc = TestClient(ai_main.app)
    resp = tc.get("/model/info", headers={"X-Internal-Secret": "smart_grocery_internal_secret_token_987654321"})
    assert resp.status_code == 503


def test_authorized_cart_recommendation_has_no_fabricated_mba_metrics(client):
    mock_rec = GroceryRecommender.__new__(GroceryRecommender)
    mock_rec.is_loaded = False
    mock_rec.item_embeddings = None
    mock_rec.popular_product_ids = [10, 15]
    mock_rec.product_names = {10: "Salted Butter", 15: "Aged Royal Basmati Rice"}
    mock_rec.user_to_idx = {}
    mock_rec.item_to_idx = {}
    mock_rec.user_purchases = {}
    mock_rec.metrics = {}

    with patch.object(ai_main, "recommender", mock_rec):
        resp = client.post(
            "/recommendations/cart",
            json={"cartProductIds": [1], "limit": 2},
            headers={"X-Internal-Secret": "test_internal_secret_value_012345"},
        )

    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 2
    for item in items:
        assert item["support"] is None
        assert item["confidence"] is None
        assert item["lift"] is None
        assert item["isAssociationRule"] is False
        assert item["metricsAvailable"] is False


def test_meal_planner_unmatched_ingredients_never_invent_price_or_stock(client):
    with patch("assistant.search_store_catalog", return_value=[]):
        resp = client.post(
            "/meal-to-cart/plan",
            json={"dishName": "Dal Tadka", "servings": 2},
            headers={"X-Internal-Secret": "test_internal_secret_value_012345"},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["estimatedCost"] == 0.0
    assert data["deliveryFee"] == 0.0
    for ing in data["ingredients"]:
        assert ing["matchedProduct"] is None
        assert ing["matchStatus"] == "UNMATCHED"
        assert ing["pricePerPack"] is None
        assert ing["inStock"] is False
        assert ing["selected"] is False


def test_chat_endpoint_sanitizes_llm_errors_and_uses_mocked_llm(client):
    failing_llm = MagicMock()
    failing_llm.invoke.side_effect = RuntimeError("SENSITIVE_INTERNAL_URL_LEAK")

    test_assistant = GroceryAssistant.__new__(GroceryAssistant)
    test_assistant.llm = failing_llm

    with patch.object(ai_main, "assistant", test_assistant), patch("assistant.search_store_catalog", return_value=[]):
        resp = client.post(
            "/chat",
            json={"message": "Suggest breakfast staples"},
            headers={"X-Internal-Secret": "test_internal_secret_value_012345"},
        )

    assert resp.status_code == 200
    reply = resp.json()["reply"]
    assert "SENSITIVE_INTERNAL_URL_LEAK" not in reply
    assert "BasketIQ" in reply
