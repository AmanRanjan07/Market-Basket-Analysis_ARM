"""Phase 10.1 & 10.2 regression tests for startup scripts, offline demo security, privacy, image checkpoint, and CDN-free index.html."""

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_startup_scripts_do_not_print_credentials():
    for rel in ("scripts/start_basketiq_local.ps1", "scripts/start_basketiq_local.sh"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        output_lines = [
            line for line in text.splitlines()
            if re.search(r"(Write-Host|echo)\b", line)
        ]
        joined = "\n".join(output_lines)
        assert "BasketIQ_Phase9_Test_Admin_2026!" not in joined, f"Password printed in {rel}"
        assert "admin.test@basketiq.local" not in joined, f"Admin email printed in {rel}"


def test_index_html_has_no_external_cdn_links():
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    for blocked in (
        "fonts.googleapis.com",
        "fonts.gstatic.com",
        "checkout.razorpay.com",
        "cdn.jsdelivr.net",
        "unpkg.com",
        "cdnjs.cloudflare.com",
    ):
        assert blocked not in html, f"External CDN reference '{blocked}' found in frontend/index.html"


def test_offline_demo_cache_complete_and_valid():
    public_dir = ROOT / "frontend" / "public" / "offline_demo"
    manifest_path = public_dir / "offline_cache_manifest.json"
    assert manifest_path.exists(), "offline_cache_manifest.json missing in frontend/public/offline_demo"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["endpoints_failed"] == 0
    assert manifest["endpoints_cached"] == 28
    assert manifest["cdn_refs"] == []

    for item in manifest["results"]:
        snap = public_dir / f"{item['endpoint']}.json"
        assert snap.exists(), f"Missing snapshot {snap.name}"
        parsed = json.loads(snap.read_text(encoding="utf-8"))
        assert parsed is not None


def test_offline_snapshots_contain_no_secrets_pii_or_cost_price():
    email_rx = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    jwt_rx = re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")
    secret_rx = re.compile(r"(AIzaSy|rzp_live|rzp_test|test-only-internal-service-secret-key|BasketIQ_Phase9_Test_Admin_2026!)")
    payment_rx = re.compile(r"\b(pay_[A-Za-z0-9]{6,}|order_sim_[A-Za-z0-9]+|ORD-[0-9]{8}-[A-Z0-9]+)\b")

    for folder in (ROOT / "frontend" / "public" / "offline_demo", ROOT / "data" / "offline_demo"):
        for f in folder.glob("*.json"):
            text = f.read_text(encoding="utf-8")
            assert not email_rx.search(text), f"Email address leaked in {f}"
            assert not jwt_rx.search(text), f"JWT token leaked in {f}"
            assert not secret_rx.search(text), f"Secret/credential leaked in {f}"
            assert not payment_rx.search(text), f"Payment/order ID leaked in {f}"
            if f.name.startswith("catalogue_page"):
                assert '"costPrice"' not in text, f"Wholesale costPrice leaked in {f}"


def test_offline_authorization_and_mutation_guards_in_frontend():
    protected = (ROOT / "frontend" / "src" / "components" / "ProtectedRoute.jsx").read_text(encoding="utf-8")
    client_js = (ROOT / "frontend" / "src" / "api" / "client.js").read_text(encoding="utf-8")
    fallback_js = (ROOT / "frontend" / "src" / "api" / "offlineFallback.js").read_text(encoding="utf-8")
    admin_jsx = (ROOT / "frontend" / "src" / "pages" / "AdminDashboardPage.jsx").read_text(encoding="utf-8")

    # Offline admin requires explicit ?offline=1 and revokes on reconnect
    assert "offline=1" in protected
    assert "__BASKETIQ_OFFLINE_ADMIN__" in protected
    assert "reconnected" in protected

    # Client blocks non-GET mutations when in offline presentation mode
    assert "__BASKETIQ_OFFLINE_ADMIN__" in client_js
    assert "method !== 'get'" in client_js

    # Fallback requires explicit offline presentation mode for /admin and never fakes auth/orders/payments
    assert "isOfflinePresentationMode()" in fallback_js
    for blocked in ("'/auth'", "'/cart'", "'/orders'", "'/payments'"):
        assert blocked in fallback_js

    # Admin dashboard disables mutations in offline read-only mode
    assert "isOfflineReadOnly" in admin_jsx
    assert "Offline Presentation Mode (Read-Only)" in admin_jsx


def test_phase9_2_image_checkpoint_preserved():
    img_dir = ROOT / "frontend" / "public" / "images" / "products"
    webps = list(img_dir.glob("*.webp"))
    svgs = list(img_dir.glob("BIQ-*.svg"))
    manifest = json.loads(
        (ROOT / "data" / "manifests" / "product_imagery_progress_manifest.json").read_text(encoding="utf-8")
    )
    assert len(webps) >= 11, f"Expected at least 11 WebP packshots, found {len(webps)}"
    assert len(webps) == manifest["completedPhotorealisticCount"]
    assert len(svgs) == 180, f"Expected 180 SVG fallbacks, found {len(svgs)}"
    assert (ROOT / "scripts" / "resume_product_imagery.py").exists()
