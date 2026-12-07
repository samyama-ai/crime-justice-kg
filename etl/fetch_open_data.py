#!/usr/bin/env python3
"""Fetch live CC-BY-4.0 open statistical feeds from Eurostat (ICCS crime & prison) and World Bank WDI."""

from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"

# ISO-2 (Eurostat geo codes incl. EL->GRC, UK->GBR) to ISO-3166-1 alpha-3 + metadata
EUROSTAT_GEO_TO_ISO3: dict[str, tuple[str, str, str, str]] = {
    "AT": ("AUT", "Austria", "Europe & Central Asia", "Civil law"),
    "BE": ("BEL", "Belgium", "Europe & Central Asia", "Civil law"),
    "BG": ("BGR", "Bulgaria", "Europe & Central Asia", "Civil law"),
    "CH": ("CHE", "Switzerland", "Europe & Central Asia", "Civil law"),
    "CY": ("CYP", "Cyprus", "Europe & Central Asia", "Mixed common/civil law"),
    "CZ": ("CZE", "Czechia", "Europe & Central Asia", "Civil law"),
    "DE": ("DEU", "Germany", "Europe & Central Asia", "Civil law"),
    "DK": ("DNK", "Denmark", "Europe & Central Asia", "Nordic civil law"),
    "EE": ("EST", "Estonia", "Europe & Central Asia", "Civil law"),
    "EL": ("GRC", "Greece", "Europe & Central Asia", "Civil law"),
    "ES": ("ESP", "Spain", "Europe & Central Asia", "Civil law"),
    "FI": ("FIN", "Finland", "Europe & Central Asia", "Nordic civil law"),
    "FR": ("FRA", "France", "Europe & Central Asia", "Civil law"),
    "HR": ("HRV", "Croatia", "Europe & Central Asia", "Civil law"),
    "HU": ("HUN", "Hungary", "Europe & Central Asia", "Civil law"),
    "IE": ("IRL", "Ireland", "Europe & Central Asia", "Common law"),
    "IS": ("ISL", "Iceland", "Europe & Central Asia", "Nordic civil law"),
    "IT": ("ITA", "Italy", "Europe & Central Asia", "Civil law"),
    "LT": ("LTU", "Lithuania", "Europe & Central Asia", "Civil law"),
    "LU": ("LUX", "Luxembourg", "Europe & Central Asia", "Civil law"),
    "LV": ("LVA", "Latvia", "Europe & Central Asia", "Civil law"),
    "MT": ("MLT", "Malta", "Europe & Central Asia", "Mixed civil/common law"),
    "NL": ("NLD", "Netherlands", "Europe & Central Asia", "Civil law"),
    "NO": ("NOR", "Norway", "Europe & Central Asia", "Nordic civil law"),
    "PL": ("POL", "Poland", "Europe & Central Asia", "Civil law"),
    "PT": ("PRT", "Portugal", "Europe & Central Asia", "Civil law"),
    "RO": ("ROU", "Romania", "Europe & Central Asia", "Civil law"),
    "RS": ("SRB", "Serbia", "Europe & Central Asia", "Civil law"),
    "SE": ("SWE", "Sweden", "Europe & Central Asia", "Nordic civil law"),
    "SI": ("SVN", "Slovenia", "Europe & Central Asia", "Civil law"),
    "SK": ("SVK", "Slovakia", "Europe & Central Asia", "Civil law"),
    "TR": ("TUR", "Turkiye", "Europe & Central Asia", "Civil law"),
}

EXTRA_COUNTRIES: dict[str, tuple[str, str, str, str]] = {
    "IND": ("IN", "India", "South Asia", "Common law & statutory codes (IPC/BNS)"),
    "USA": ("US", "United States", "North America", "Common law & federal/state statutory codes"),
    "GBR": ("GB", "United Kingdom", "Europe & Central Asia", "Common law"),
    "AUS": ("AU", "Australia", "East Asia & Pacific", "Common law"),
    "CAN": ("CA", "Canada", "North America", "Common law & Criminal Code (bilingual)"),
    "JPN": ("JP", "Japan", "East Asia & Pacific", "Civil law"),
    "KOR": ("KR", "Republic of Korea", "East Asia & Pacific", "Civil law"),
    "NZL": ("NZ", "New Zealand", "East Asia & Pacific", "Common law"),
    "BRA": ("BR", "Brazil", "Latin America & Caribbean", "Civil law"),
    "MEX": ("MX", "Mexico", "Latin America & Caribbean", "Civil law"),
    "ZAF": ("ZA", "South Africa", "Sub-Saharan Africa", "Mixed Roman-Dutch & common law"),
}

WB_INDICATORS: dict[str, str] = {
    "VC.IHR.PSRC.P5": "homicide_rate_per_100k",
    "NY.GDP.PCAP.PP.CD": "gdp_pcap_ppp",
    "SI.POV.GINI": "gini_index",
    "SL.UEM.1524.ZS": "youth_unemployment_pct",
    "SP.URB.TOTL.IN.ZS": "urbanization_pct",
    "SP.POP.TOTL": "population",
}


def _fetch_json(url: str, cache_path: Path) -> Any:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if cache_path.exists() and cache_path.stat().st_size > 100:
        return json.loads(cache_path.read_text(encoding="utf-8"))
    req = urllib.request.Request(url, headers={"User-Agent": "Samyama-CrimeJusticeKG/1.0 (Apache-2.0)"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    cache_path.write_bytes(raw)
    return json.loads(raw.decode("utf-8"))


def decode_jsonstat(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Decode Eurostat JSON-stat v2 cube into flat records."""
    dims: list[str] = payload["id"]
    sizes: list[int] = payload["size"]
    values: dict[str, float] = payload.get("value", {})

    idx_to_code: list[dict[int, str]] = []
    for d in dims:
        cat_index: dict[str, int] = payload["dimension"][d]["category"]["index"]
        idx_to_code.append({pos: code for code, pos in cat_index.items()})

    strides = [1] * len(sizes)
    for i in range(len(sizes) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]

    out: list[dict[str, Any]] = []
    for flat_str, val in values.items():
        if val is None:
            continue
        rem = int(flat_str)
        rec: dict[str, Any] = {"value": float(val)}
        for i, d in enumerate(dims):
            coord = rem // strides[i]
            rem = rem % strides[i]
            rec[d] = idx_to_code[i][coord]
        out.append(rec)
    return out


def fetch_all_open_feeds() -> dict[str, Any]:
    """Fetch and decode Eurostat ICCS crime, Eurostat prison capacity, and World Bank WDI."""
    euro_crime_url = (
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/crim_off_cat"
        "?format=JSON&lang=EN&unit=P_HTHAB&time=2021&time=2022"
    )
    euro_pris_url = (
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/crim_pris_cap"
        "?format=JSON&lang=EN&time=2021&time=2022"
    )
    euro_crime_raw = _fetch_json(euro_crime_url, RAW_DIR / "eurostat_crim_off_cat_2021_2022.json")
    euro_pris_raw = _fetch_json(euro_pris_url, RAW_DIR / "eurostat_crim_pris_cap_2021_2022.json")

    all_iso3 = sorted({v[0] for v in EUROSTAT_GEO_TO_ISO3.values()} | set(EXTRA_COUNTRIES.keys()))
    iso_joined = ";".join(all_iso3)

    wb_records: dict[tuple[str, int], dict[str, float]] = {}
    for ind_code, field_name in WB_INDICATORS.items():
        wb_url = (
            f"https://api.worldbank.org/v2/country/{iso_joined}/indicator/{ind_code}"
            "?date=2021:2022&per_page=1000&format=json"
        )
        safe_name = ind_code.lower().replace(".", "_")
        payload = _fetch_json(wb_url, RAW_DIR / f"worldbank_{safe_name}_2021_2022.json")
        if isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list):
            for entry in payload[1]:
                iso3 = entry.get("countryiso3code")
                yr = entry.get("date")
                val = entry.get("value")
                if iso3 and yr and val is not None:
                    wb_records.setdefault((iso3, int(yr)), {})[field_name] = float(val)

    digests = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(RAW_DIR.glob("*.json"))
    }
    (RAW_DIR / "manifest_sha256.json").write_text(json.dumps(digests, indent=2) + "\n", encoding="utf-8")

    return {
        "eurostat_crime": decode_jsonstat(euro_crime_raw),
        "eurostat_prison": decode_jsonstat(euro_pris_raw),
        "worldbank": wb_records,
        "digests": digests,
    }


if __name__ == "__main__":
    data = fetch_all_open_feeds()
    print(
        f"Fetched {len(data['eurostat_crime'])} Eurostat ICCS rows, "
        f"{len(data['eurostat_prison'])} Eurostat prison rows, "
        f"{len(data['worldbank'])} World Bank country-year contexts."
    )
