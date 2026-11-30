"""Regression tests for Strategy B 80-product curated storefront."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ai-service"))

from assistant_engine.tools import load_local_catalogue_fixture


def test_storefront_curation_counts_and_categories():
    storefront = load_local_catalogue_fixture(storefront_only=True)
    research = load_local_catalogue_fixture(storefront_only=False)

    assert len(storefront) == 80
    assert len(research) == 180

    categories = {p.categorySlug for p in storefront}
    assert len(categories) == 10

    webp_count = sum(1 for p in storefront if str(p.imageUrl or "").endswith(".webp"))
    assert webp_count == 80


def test_storefront_manifest_preserves_original_180_manifest():
    orig = json.loads((ROOT / "data/manifests/product_imagery_progress_manifest.json").read_text(encoding="utf-8"))
    sf = json.loads((ROOT / "data/manifests/storefront_imagery_progress_manifest.json").read_text(encoding="utf-8"))

    assert orig["totalProducts"] == 180
    assert sf["totalStorefrontProducts"] == 80
    assert sf["completedPhotorealisticCount"] == 29
    assert sf["completedBlender3DCount"] == 51
    assert sf["completedTotalCount"] == 80
    assert sf["remainingPendingCount"] == 0
