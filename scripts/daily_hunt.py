#!/usr/bin/env python3
"""LeadHunter VN — Daily Cloud Lead Hunter (stdlib-only, zero external deps).

Queries Overpass API (OpenStreetMap) for fresh Spa & Nha khoa leads in
TP. Hồ Chí Minh and Hà Nội, scores them for web-design outreach, attaches
personalized demo-spa.html URLs, and writes data/latest-leads.json with a
UTC+7 timestamp.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

USER_AGENT = "LeadHunterVN-CloudCron/1.0 (+https://github.com/nguyenhuuquochuyit/leadhunter-vn)"
DEMO_BASE_URL = "https://nguyenhuuquochuyit.github.io/leadhunter-vn/demo-spa.html"

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

VN_TZ = timezone(timedelta(hours=7))

# (city_id, city_label, bbox=(south, west, north, east))
CITIES: List[Tuple[str, str, Tuple[float, float, float, float]]] = [
    ("hcm", "TP. Hồ Chí Minh", (10.72, 106.62, 10.84, 106.76)),
    ("hn", "Hà Nội", (20.97, 105.77, 21.08, 105.89)),
]

# (cat_param, category_label, osm_filters)
CATEGORIES: List[Tuple[str, str, List[str]]] = [
    (
        "spa",
        "Spa & Thẩm mỹ viện",
        [
            '["shop"="beauty"]',
            '["shop"="massage"]',
            '["amenity"="spa"]',
            '["leisure"="spa"]',
            '["name"~"spa|thẩm mỹ|massage|nail|skincare|beauty",i]',
        ],
    ),
    (
        "dental",
        "Nha khoa",
        [
            '["amenity"="dentist"]',
            '["healthcare"="dentist"]',
            '["name"~"nha khoa|dental|dentist|răng hàm mặt",i]',
        ],
    ),
]

PER_BUCKET_LIMIT = 45
REQUEST_TIMEOUT_SEC = 20


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def normalize_vn_phone(raw: str) -> str:
    if not raw:
        return ""
    first = re.split(r"[;/,]", raw)[0].strip()
    digits = re.sub(r"[^\d+]", "", first)
    if digits.startswith("+84"):
        digits = "0" + digits[3:]
    elif digits.startswith("84") and len(digits) >= 10:
        digits = "0" + digits[2:]
    if len(digits) < 9 or len(digits) > 12:
        return first
    return digits


def build_zalo_url(phone: str) -> str:
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("84") and len(digits) >= 10:
        digits = "0" + digits[2:]
    if len(digits) == 10 and digits[:2] in {"03", "05", "07", "08", "09"}:
        return f"https://zalo.me/{digits}"
    return ""


def extract_address(tags: Dict[str, Any], city_label: str) -> str:
    parts: List[str] = []
    housenumber = str(tags.get("addr:housenumber") or "").strip()
    street = str(tags.get("addr:street") or "").strip()
    if housenumber and street:
        parts.append(f"{housenumber} {street}")
    elif street:
        parts.append(street)
    elif tags.get("addr:full"):
        parts.append(str(tags["addr:full"]).strip())

    for key in ("addr:subdistrict", "addr:ward", "addr:district", "addr:city"):
        val = str(tags.get(key) or "").strip()
        if val and val not in parts:
            parts.append(val)

    if not parts:
        return city_label
    return ", ".join(parts)


def build_demo_url(name: str, phone: str, address: str, cat_param: str) -> str:
    params = {
        "shop": name,
        "phone": phone,
        "addr": address,
        "cat": cat_param,
    }
    query = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    return f"{DEMO_BASE_URL}?{query}"


def score_lead(lead: Dict[str, Any]) -> Tuple[int, List[str]]:
    score = 25
    opportunities: List[str] = []

    has_phone = bool(lead["phone"])
    has_zalo = bool(lead["zalo"])
    has_email = bool(lead["email"])
    has_web = bool(lead["website"])
    has_fb = bool(lead["facebook"])

    if has_phone:
        score += 25
        opportunities.append("Có SĐT liên hệ ngay")
    if has_zalo:
        score += 10
        opportunities.append("Nhắn Zalo trực tiếp")
    if has_email:
        score += 10
    if has_fb:
        score += 5

    if not has_web:
        score += 30
        opportunities.append("Chưa có Website")
    elif lead["website"].lower().startswith("http://"):
        score += 15
        opportunities.append("Website chưa có HTTPS")

    if not has_fb:
        opportunities.append("Chưa thấy link Facebook")

    if lead["address"]:
        score += 5

    return min(score, 100), opportunities


def build_overpass_query(
    bbox: Tuple[float, float, float, float], filters: List[str], cap: int
) -> str:
    s, w, n, e = bbox
    bbox_str = f"{s},{w},{n},{e}"
    lines = []
    for f in filters:
        lines.append(f'  node{f}["name"]({bbox_str});')
        lines.append(f'  way{f}["name"]({bbox_str});')
    body = "\n".join(lines)
    return f"[out:json][timeout:18];\n(\n{body}\n);\nout center {cap};"


def query_overpass(overpass_ql: str) -> List[Dict[str, Any]]:
    payload_bytes = urllib.parse.urlencode({"data": overpass_ql}).encode("utf-8")
    last_error = "unknown"

    for endpoint in OVERPASS_MIRRORS:
        req = urllib.request.Request(
            endpoint,
            data=payload_bytes,
            headers={
                "User-Agent": USER_AGENT,
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SEC) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    return data.get("elements", [])
                last_error = f"HTTP {resp.status} from {endpoint}"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            last_error = f"{endpoint}: {exc}"

    raise RuntimeError(f"All Overpass mirrors failed: {last_error}")


def hunt_daily_leads() -> Dict[str, Any]:
    started = time.monotonic()
    seen_keys = set()
    all_leads: List[Dict[str, Any]] = []
    errors: List[str] = []

    for city_id, city_label, bbox in CITIES:
        for cat_param, cat_label, filters in CATEGORIES:
            ql = build_overpass_query(bbox, filters, cap=PER_BUCKET_LIMIT * 2)
            try:
                elements = query_overpass(ql)
            except RuntimeError as exc:
                errors.append(f"{city_label} / {cat_label}: {exc}")
                continue

            bucket_count = 0
            for el in elements:
                tags = el.get("tags") or {}
                name = str(tags.get("name") or "").strip()
                if not name:
                    continue

                dedup_key = f"{city_id}::{normalize_text(name)}"
                if dedup_key in seen_keys:
                    continue
                seen_keys.add(dedup_key)

                lat = el.get("lat")
                lon = el.get("lon")
                if lat is None or lon is None:
                    center = el.get("center") or {}
                    lat = center.get("lat")
                    lon = center.get("lon")

                raw_phone = (
                    tags.get("phone")
                    or tags.get("contact:phone")
                    or tags.get("contact:mobile")
                    or tags.get("mobile")
                    or ""
                )
                phone = normalize_vn_phone(str(raw_phone))
                zalo = build_zalo_url(phone)

                website = str(
                    tags.get("website")
                    or tags.get("contact:website")
                    or tags.get("url")
                    or ""
                ).strip()
                if website and not website.startswith(("http://", "https://")):
                    website = "https://" + website

                facebook = str(
                    tags.get("contact:facebook") or tags.get("facebook") or ""
                ).strip()
                if facebook and not facebook.startswith("http"):
                    facebook = "https://facebook.com/" + facebook.lstrip("/")

                email = str(
                    tags.get("email") or tags.get("contact:email") or ""
                ).strip().lower()

                address = extract_address(tags, city_label)
                maps_url = (
                    f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
                    if lat is not None and lon is not None
                    else f"https://www.google.com/maps/search/?api=1&query={urllib.parse.quote_plus(name + ' ' + city_label)}"
                )

                lead: Dict[str, Any] = {
                    "id": f"{el.get('type', 'n')}_{el.get('id', len(all_leads))}",
                    "name": name,
                    "category": cat_label,
                    "cat": cat_param,
                    "city": city_label,
                    "address": address,
                    "phone": phone,
                    "zalo": zalo,
                    "email": email,
                    "website": website,
                    "facebook": facebook,
                    "maps_url": maps_url,
                    "demo_url": build_demo_url(name, phone, address, cat_param),
                    "lat": lat,
                    "lon": lon,
                }
                lead["score"], lead["opportunities"] = score_lead(lead)
                all_leads.append(lead)
                bucket_count += 1
                if bucket_count >= PER_BUCKET_LIMIT:
                    break

    all_leads.sort(
        key=lambda x: (x["score"], bool(x["phone"]), bool(x["zalo"]), bool(x["email"]), x["name"]),
        reverse=True,
    )

    now_vn = datetime.now(VN_TZ)
    elapsed_sec = round(time.monotonic() - started, 2)

    stats = {
        "total": len(all_leads),
        "with_phone": sum(1 for x in all_leads if x["phone"]),
        "with_zalo": sum(1 for x in all_leads if x["zalo"]),
        "with_email": sum(1 for x in all_leads if x["email"]),
        "without_website": sum(1 for x in all_leads if not x["website"]),
        "hot_leads_80_plus": sum(1 for x in all_leads if x["score"] >= 80),
        "by_city": {
            city_label: sum(1 for x in all_leads if x["city"] == city_label)
            for _, city_label, _ in CITIES
        },
        "by_category": {
            cat_label: sum(1 for x in all_leads if x["category"] == cat_label)
            for _, cat_label, _ in CATEGORIES
        },
    }

    return {
        "generated_at": now_vn.isoformat(timespec="seconds"),
        "timezone": "Asia/Ho_Chi_Minh (UTC+7)",
        "elapsed_seconds": elapsed_sec,
        "source": "OpenStreetMap Overpass API",
        "stats": stats,
        "errors": errors,
        "leads": all_leads,
    }


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    out_path = repo_root / "data" / "latest-leads.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    payload = hunt_daily_leads()
    if payload["stats"]["total"] == 0:
        print("ERROR: 0 leads collected from Overpass API.", file=sys.stderr)
        for err in payload["errors"]:
            print(f"  - {err}", file=sys.stderr)
        return 1

    out_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    s = payload["stats"]
    print(
        f"Saved {s['total']} leads to {out_path} "
        f"(phone={s['with_phone']}, zalo={s['with_zalo']}, "
        f"no_web={s['without_website']}, hot80+={s['hot_leads_80_plus']}, "
        f"elapsed={payload['elapsed_seconds']}s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
