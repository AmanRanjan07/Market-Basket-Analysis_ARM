"""Official UCI Online Retail II (ID=502) dataset acquisition & provenance recorder."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "external" / "uci_online_retail_ii" / "raw"
OUT_META = ROOT / "data" / "external" / "uci_online_retail_ii" / "uci_provenance_metadata.json"

UCI_API_URL = "https://archive.ics.uci.edu/api/dataset?id=502"
UCI_PAGE_URL = "https://archive.ics.uci.edu/dataset/502/online+retail+ii"
CANDIDATE_URLS = [
    "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip",
    "https://archive.ics.uci.edu/static/public/502/online_retail_ii.zip",
    "https://archive.ics.uci.edu/ml/machine-learning-databases/00502/online_retail_II.xlsx",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    req_meta = urllib.request.Request(UCI_API_URL, headers={"User-Agent": "BasketIQ-Academic-Research/1.0"})
    with urllib.request.urlopen(req_meta, timeout=30) as resp:
        api_payload = json.loads(resp.read().decode("utf-8"))
    d = api_payload.get("data", api_payload)

    # Discover official static links from UCI landing page as well
    req_page = urllib.request.Request(UCI_PAGE_URL, headers={"User-Agent": "Mozilla/5.0"})
    page_html = urllib.request.urlopen(req_page, timeout=30).read().decode("utf-8", errors="ignore")
    found_urls = re.findall(r"https://archive\.ics\.uci\.edu/static/public/502/[^\"'<>\s]+", page_html)
    rel_urls = [f"https://archive.ics.uci.edu{u}" for u in re.findall(r"/static/public/502/[^\"'<>\s]+", page_html)]

    ordered_urls = []
    for u in ([d.get("data_url")] if d.get("data_url") else []) + found_urls + rel_urls + CANDIDATE_URLS:
        if u and u not in ordered_urls:
            ordered_urls.append(u)

    downloaded_path: Path | None = None
    used_url: str | None = None
    errors: list[str] = []

    for url in ordered_urls:
        fname = url.split("/")[-1].replace("+", "_") or "online_retail_ii.zip"
        target = RAW_DIR / fname
        if target.exists() and target.stat().st_size > 1_000_000:
            downloaded_path = target
            used_url = url
            break
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "BasketIQ-Academic-Research/1.0"})
            with urllib.request.urlopen(req, timeout=180) as r:
                content_len = r.headers.get("Content-Length")
                with target.open("wb") as out:
                    while True:
                        buf = r.read(1024 * 512)
                        if not buf:
                            break
                        out.write(buf)
            downloaded_path = target
            used_url = url
            break
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            errors.append(f"{url} -> {exc}")
            if target.exists() and target.stat().st_size == 0:
                target.unlink()

    if downloaded_path is None:
        raise RuntimeError(f"Failed to download official UCI Online Retail II dataset. Attempts: {errors}")

    extracted_files = []
    if downloaded_path.suffix.lower() == ".zip":
        with zipfile.ZipFile(downloaded_path, "r") as zf:
            for member in zf.namelist():
                safe_name = Path(member).name
                if not safe_name:
                    continue
                out_file = RAW_DIR / safe_name
                if not out_file.exists():
                    with zf.open(member) as src, out_file.open("wb") as dst:
                        dst.write(src.read())
                extracted_files.append({
                    "filename": safe_name,
                    "size_bytes": out_file.stat().st_size,
                    "sha256": sha256_file(out_file),
                })

    provenance = {
        "official_title": d.get("name"),
        "uci_dataset_id": d.get("id", 502),
        "official_landing_page": UCI_PAGE_URL,
        "download_url": used_url,
        "creators": d.get("creators"),
        "year_created": d.get("year_created"),
        "doi": d.get("doi"),
        "license": d.get("license"),
        "intro_paper": d.get("intro_paper"),
        "additional_info": d.get("additional_info"),
        "raw_archive": {
            "filename": downloaded_path.name,
            "size_bytes": downloaded_path.stat().st_size,
            "sha256": sha256_file(downloaded_path),
        },
        "extracted_files": extracted_files,
        "attempt_errors": errors,
    }
    OUT_META.write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    print(json.dumps({
        "download_url": used_url,
        "raw_archive": provenance["raw_archive"],
        "extracted_files": extracted_files,
        "creators": d.get("creators"),
        "license": d.get("license"),
        "doi": d.get("doi"),
        "year_created": d.get("year_created"),
    }, indent=2))


if __name__ == "__main__":
    main()
