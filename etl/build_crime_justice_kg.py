#!/usr/bin/env python3
"""Build crime-justice-kg (.sgsnap) from live Eurostat/World Bank feeds + primary statutory/NCRB tables."""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any

from etl.fetch_open_data import (
    EUROSTAT_GEO_TO_ISO3,
    EXTRA_COUNTRIES,
    fetch_all_open_feeds,
)
from etl.reference_data import (
    ACTS,
    COUNTING_METHODOLOGIES,
    ICCS_HIERARCHY,
    INDIA_STATE_BORDERS,
    INDIA_STATES_NCRB_2022,
    INDIA_ZONES,
    NATIONAL_COMPARATORS_2022,
    STATUTE_SECTIONS,
    STATUTE_TRANSITIONS,
    VICTIMIZATION_DARK_FIGURE,
)
from etl.sgsnap_io import write_sgsnap

ROOT = Path(__file__).resolve().parent.parent
SNAP_OUT = ROOT / "data" / "snapshots" / "crime-justice.sgsnap"
QUERIES_FILE = ROOT / "queries" / "crime-justice.sgqueries"

# Semantic concept anchors for deterministic 64d unit-norm statutory embeddings (HNSW cosine search)
SEMANTIC_CONCEPTS: list[tuple[str, ...]] = [
    ("murder", "homicide", "killing", "death", "malice", "lynching"),
    ("negligent", "negligence", "rash", "vehicular", "hit-and-run", "driving"),
    ("suicide", "abetment", "instigating"),
    ("attempt", "attempted"),
    ("grievous", "hurt", "assault", "weapon", "weapons", "bodily", "injury"),
    ("acid", "burns", "corrosive", "disfigurement"),
    ("woman", "modesty", "domestic", "cruelty", "dowry", "marriage", "husband"),
    ("rape", "sexual", "penetration", "consent", "penetrative"),
    ("child", "minor", "children", "pornographic", "csam", "guardianship"),
    ("kidnapping", "abducting", "liberty", "detaining"),
    ("theft", "movable", "stealing", "snatching", "seizure", "property"),
    ("robbery", "dacoity", "force", "extortion", "highway", "conjoint"),
    ("burglary", "house-breaking", "trespass", "dwelling", "nocturnal"),
    ("cheating", "fraud", "deceiving", "dishonestly", "wire", "representation", "impersonation", "personation"),
    ("computer", "cyber", "electronic", "password", "unauthorized", "malware", "phishing", "network"),
    ("organised", "organized", "syndicate", "racketeering", "rico", "continuing"),
    ("terrorist", "terror", "sovereignty", "integrity", "security"),
    ("narcotic", "drugs", "psychotropic", "controlled", "manufactured"),
    ("arms", "firearms", "ammunition", "prohibited"),
    ("bribed", "bribery", "corruption", "servant", "undue", "advantage"),
    ("money-laundering", "laundering", "proceeds", "untainted", "monetary"),
    ("rioting", "unlawful", "assembly"),
    ("fir", "zero-fir", "e-fir", "forensic", "procedural", "cognizable"),
]


def compute_statute_embedding(text: str, iccs_code: str, dim: int = 64) -> list[float]:
    """Compute a deterministic, unit-norm 64d semantic feature vector over statutory definitions."""
    vec = [0.0] * dim
    tokens = set(re.findall(r"[a-z0-9-]+", text.lower()))
    # First 23 dims: explicit legal-behavioural concept activations
    for idx, group in enumerate(SEMANTIC_CONCEPTS):
        hits = sum(1 for w in group if w in tokens or any(w in t for t in tokens))
        if hits:
            vec[idx] = 1.0 + 0.35 * math.log1p(hits)
    # Dims 24..34: ICCS top-level division signal (cross-lingual behavioural anchor)
    m = re.match(r"ICCS(\d{2})", iccs_code)
    if m:
        div_idx = int(m.group(1))
        if 1 <= div_idx <= 11:
            vec[23 + div_idx] = 1.15
    # Remaining dims 35..63: signed character-4gram / token-stem random projection
    words = [w for w in tokens if len(w) >= 4]
    for w in words:
        stem = w[:5]
        digest = hashlib.blake2b(stem.encode("utf-8"), digest_size=8).digest()
        bucket = 35 + (digest[0] % (dim - 35))
        sign = 1.0 if (digest[1] & 1) == 0 else -1.0
        vec[bucket] += sign * 0.45

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


class GraphBuilder:
    def __init__(self) -> None:
        self.nodes: list[dict[str, Any]] = []
        self.edges: list[dict[str, Any]] = []
        self.key_to_id: dict[tuple[str, str], int] = {}

    def add_node(
        self,
        label: str,
        key_val: str,
        props: dict[str, Any],
        source: str,
        license_id: str,
    ) -> int:
        k = (label, key_val)
        if k in self.key_to_id:
            return self.key_to_id[k]
        nid = len(self.nodes) + 1
        full_props = {
            **props,
            "provenance": "public-primary",
            "source": source,
            "license": license_id,
        }
        self.nodes.append({"id": nid, "labels": [label], "props": full_props})
        self.key_to_id[k] = nid
        return nid

    def add_edge(
        self,
        src: int,
        tgt: int,
        etype: str,
        source: str,
        license_id: str,
        props: dict[str, Any] | None = None,
    ) -> int:
        eid = len(self.edges) + 1
        full_props = {
            **(props or {}),
            "provenance": "public-primary",
            "source": source,
            "license": license_id,
        }
        self.edges.append({"id": eid, "src": src, "tgt": tgt, "type": etype, "props": full_props})
        return eid


def build_kg() -> dict[str, Any]:
    feeds = fetch_all_open_feeds()
    gb = GraphBuilder()

    # 1. Countries (43 countries: 32 Eurostat + 11 global peers incl. IND, USA, GBR, AUS, JPN, CAN, BRA, ZAF)
    country_ids: dict[str, int] = {}
    all_countries: dict[str, tuple[str, str, str, str]] = {}
    for iso2, (iso3, cname, wreg, ltrad) in EUROSTAT_GEO_TO_ISO3.items():
        all_countries[iso3] = (iso2, cname, wreg, ltrad)
    for iso3, (iso2, cname, wreg, ltrad) in EXTRA_COUNTRIES.items():
        all_countries[iso3] = (iso2, cname, wreg, ltrad)

    for iso3 in sorted(all_countries):
        iso2, cname, wreg, ltrad = all_countries[iso3]
        country_ids[iso3] = gb.add_node(
            "Country",
            iso3,
            {
                "iso_code": iso3,
                "iso2": iso2,
                "name": cname,
                "world_region": wreg,
                "legal_tradition": ltrad,
            },
            source="WorldBank:WDI",
            license_id="CC-BY-4.0",
        )

    # 2. UNODC ICCS 4-Level Hierarchy (:ICCSCategory + :IS_A)
    iccs_ids: dict[str, int] = {}
    for code, _parent, lvl, div, name, bdef in ICCS_HIERARCHY:
        iccs_ids[code] = gb.add_node(
            "ICCSCategory",
            code,
            {
                "iccs_code": code,
                "name": name,
                "level": lvl,
                "division": div,
                "behavioural_definition": bdef,
            },
            source="UNODC:ICCS-v1.0",
            license_id="CC-BY-4.0",
        )
    for code, parent, _lvl, _div, _name, _bdef in ICCS_HIERARCHY:
        if parent and parent in iccs_ids:
            gb.add_edge(iccs_ids[code], iccs_ids[parent], "IS_A", "UNODC:ICCS-v1.0", "CC-BY-4.0")

    # 3. Acts & StatuteSections + IPC<->BNS SUCCEEDED_BY + MAPS_TO_ICCS + 64d HNSW Embeddings
    act_ids: dict[str, int] = {}
    act_meta: dict[str, dict[str, Any]] = {}
    for act in ACTS:
        acode = str(act["act_code"])
        act_meta[acode] = act
        aid = gb.add_node(
            "Act",
            acode,
            {
                "act_code": acode,
                "name": str(act["name"]),
                "jurisdiction_iso": str(act["jurisdiction_iso"]),
                "year_enacted": int(act["year_enacted"]),
                "status": str(act["status"]),
            },
            source=str(act["source"]),
            license_id=str(act["license"]),
        )
        act_ids[acode] = aid
        c_iso = str(act["jurisdiction_iso"])
        if c_iso in country_ids:
            gb.add_edge(aid, country_ids[c_iso], "ENACTED_IN", str(act["source"]), str(act["license"]))

    sec_ids: dict[str, int] = {}
    for sid, acode, snum, title, iccs_code, max_pun, is_cog, summary in STATUTE_SECTIONS:
        am = act_meta[acode]
        vec = compute_statute_embedding(f"{title} {summary}", iccs_code)
        snid = gb.add_node(
            "StatuteSection",
            sid,
            {
                "section_id": sid,
                "act_code": acode,
                "act_name": str(am["name"]),
                "jurisdiction_iso": str(am["jurisdiction_iso"]),
                "section_number": snum,
                "title": title,
                "iccs_code": iccs_code,
                "max_punishment": max_pun,
                "is_cognizable": bool(is_cog),
                "offence_summary": summary,
                "statute_vec": vec,
            },
            source=str(am["source"]),
            license_id=str(am["license"]),
        )
        sec_ids[sid] = snid
        gb.add_edge(snid, act_ids[acode], "PART_OF_ACT", str(am["source"]), str(am["license"]))
        if iccs_code in iccs_ids:
            gb.add_edge(
                snid,
                iccs_ids[iccs_code],
                "MAPS_TO_ICCS",
                str(am["source"]),
                str(am["license"]),
                {"alignment_fidelity": "behavioural_equivalence"},
            )

    for src_sec, tgt_sec, map_type, note in STATUTE_TRANSITIONS:
        gb.add_edge(
            sec_ids[src_sec],
            sec_ids[tgt_sec],
            "SUCCEEDED_BY",
            "IndiaCode:BPR&D",
            "GODL-India",
            {
                "mapping_type": map_type,
                "effective_date": "2024-07-01",
                "change_note": note,
            },
        )

    # 4. Counting Methodologies & Victimization Survey Dark-Figure Calibrations
    for cm in COUNTING_METHODOLOGIES:
        mid = str(cm["method_id"])
        mnid = gb.add_node(
            "CountingMethodology",
            mid,
            {
                "method_id": mid,
                "name": str(cm["name"]),
                "agency": str(cm["agency"]),
                "counting_unit": str(cm["counting_unit"]),
                "multi_offence_rule": str(cm["multi_offence_rule"]),
                "principal_offence_cap": int(cm["principal_offence_cap"]),
                "comparability_warning": str(cm["comparability_warning"]),
            },
            source=str(cm["source"]),
            license_id=str(cm["license"]),
        )
        for c_iso in cm["countries"]:  # type: ignore[union-attr]
            if c_iso in country_ids:
                gb.add_edge(country_ids[c_iso], mnid, "USES_COUNTING_RULE", str(cm["source"]), str(cm["license"]))

    for vs in VICTIMIZATION_DARK_FIGURE:
        smid = str(vs["survey_metric_id"])
        c_iso = str(vs["country_iso"])
        iccs_code = str(vs["iccs_code"])
        vnid = gb.add_node(
            "VictimizationSurveyMetric",
            smid,
            {
                "survey_metric_id": smid,
                "country_iso": c_iso,
                "survey_name": str(vs["survey_name"]),
                "year": int(vs["year"]),
                "offence_domain": str(vs["offence_domain"]),
                "iccs_code": iccs_code,
                "survey_prevalence_per_100k": float(vs["survey_prevalence_per_100k"]),
                "police_reported_share_pct": float(vs["police_reported_share_pct"]),
                "dark_figure_unreported_pct": float(vs["dark_figure_unreported_pct"]),
            },
            source=str(vs["source"]),
            license_id=str(vs["license"]),
        )
        gb.add_edge(country_ids[c_iso], vnid, "HAS_VICTIMIZATION_METRIC", str(vs["source"]), str(vs["license"]))
        if iccs_code in iccs_ids:
            gb.add_edge(vnid, iccs_ids[iccs_code], "CALIBRATES_DARK_FIGURE", str(vs["source"]), str(vs["license"]))

    # 5. Live Eurostat ICCS Crime Metrics (32 European countries x 25 ICCS codes x 2021-2022)
    for row in feeds["eurostat_crime"]:
        geo = row.get("geo", "")
        iccs_code = row.get("iccs", "")
        yr_str = row.get("time", "")
        if geo not in EUROSTAT_GEO_TO_ISO3 or iccs_code not in iccs_ids or not yr_str.isdigit():
            continue
        iso3 = EUROSTAT_GEO_TO_ISO3[geo][0]
        yr = int(yr_str)
        rate = round(float(row["value"]), 3)
        mid = f"CM:{iso3}:{iccs_code}:{yr}"
        cm_nid = gb.add_node(
            "CrimeMetric",
            mid,
            {
                "metric_id": mid,
                "jurisdiction_id": iso3,
                "jurisdiction_level": "Country",
                "year": yr,
                "iccs_code": iccs_code,
                "rate_per_100k": rate,
                "metric_basis": "police_recorded",
            },
            source="Eurostat:crim_off_cat",
            license_id="CC-BY-4.0",
        )
        gb.add_edge(country_ids[iso3], cm_nid, "HAS_CRIME_METRIC", "Eurostat:crim_off_cat", "CC-BY-4.0")
        gb.add_edge(cm_nid, iccs_ids[iccs_code], "TRACKS_CATEGORY", "Eurostat:crim_off_cat", "CC-BY-4.0")

    # 6. Live Eurostat Prison Capacity & Occupancy Metrics
    pris_grouped: dict[tuple[str, int], dict[str, float]] = {}
    for row in feeds["eurostat_prison"]:
        geo = row.get("geo", "")
        yr_str = row.get("time", "")
        if geo not in EUROSTAT_GEO_TO_ISO3 or not yr_str.isdigit():
            continue
        iso3 = EUROSTAT_GEO_TO_ISO3[geo][0]
        key = (iso3, int(yr_str))
        indic = row.get("indic_cr", "")
        unit = row.get("unit", "")
        pris_grouped.setdefault(key, {})[f"{indic}:{unit}"] = float(row["value"])

    for (iso3, yr), vals in sorted(pris_grouped.items()):
        act_nr = vals.get("PRIS_ACT_CAP:NR")
        off_nr = vals.get("PRIS_OFF_CAP:NR")
        act_rate = vals.get("PRIS_ACT_CAP:P_HTHAB")
        if act_nr is None and act_rate is None:
            continue
        occ_pct = round((act_nr / off_nr) * 100.0, 2) if (act_nr and off_nr and off_nr > 0) else None
        pmid = f"PRIS:{iso3}:{yr}"
        p_nid = gb.add_node(
            "PrisonMetric",
            pmid,
            {
                "prison_metric_id": pmid,
                "jurisdiction_id": iso3,
                "jurisdiction_level": "Country",
                "year": yr,
                "prisoners_per_100k": round(act_rate, 2) if act_rate is not None else 0.0,
                "official_capacity": int(round(off_nr)) if off_nr is not None else 0,
                "actual_inmates": int(round(act_nr)) if act_nr is not None else 0,
                "occupancy_rate_pct": occ_pct if occ_pct is not None else 0.0,
            },
            source="Eurostat:crim_pris_cap",
            license_id="CC-BY-4.0",
        )
        gb.add_edge(country_ids[iso3], p_nid, "HAS_PRISON_METRIC", "Eurostat:crim_pris_cap", "CC-BY-4.0")

    # 7. Live World Bank Socio-Economic & Homicide Contexts (2021-2022)
    for (iso3, yr), wvals in sorted(feeds["worldbank"].items()):
        if iso3 not in country_ids or not wvals:
            continue
        cid = f"SE:{iso3}:{yr}"
        props: dict[str, Any] = {"context_id": cid, "country_iso": iso3, "year": yr}
        for k, v in wvals.items():
            props[k] = round(v, 3) if k != "population" else int(round(v))
        se_nid = gb.add_node("SocioeconomicContext", cid, props, "WorldBank:WDI", "CC-BY-4.0")
        gb.add_edge(country_ids[iso3], se_nid, "HAS_SOCIOECONOMIC_CONTEXT", "WorldBank:WDI", "CC-BY-4.0")

        # Ensure non-Eurostat WB peers also expose standardized ICCS0101 homicide CrimeMetric
        if "homicide_rate_per_100k" in wvals and f"CM:{iso3}:ICCS0101:{yr}" not in {k[1] for k in gb.key_to_id if k[0] == "CrimeMetric"}:
            mid = f"CM:{iso3}:ICCS0101:{yr}"
            cm_nid = gb.add_node(
                "CrimeMetric",
                mid,
                {
                    "metric_id": mid,
                    "jurisdiction_id": iso3,
                    "jurisdiction_level": "Country",
                    "year": yr,
                    "iccs_code": "ICCS0101",
                    "rate_per_100k": round(float(wvals["homicide_rate_per_100k"]), 3),
                    "metric_basis": "police_recorded",
                },
                source="WorldBank:WDI",
                license_id="CC-BY-4.0",
            )
            gb.add_edge(country_ids[iso3], cm_nid, "HAS_CRIME_METRIC", "WorldBank:WDI", "CC-BY-4.0")
            gb.add_edge(cm_nid, iccs_ids["ICCS0101"], "TRACKS_CATEGORY", "WorldBank:WDI", "CC-BY-4.0")

    # 8. National Comparator Crime, Justice-Funnel & Prison Baselines (IND, USA, GBR, AUS)
    comp_map = [
        ("homicide_rate", "ICCS0101"),
        ("assault_rate", "ICCS020111"),
        ("robbery_rate", "ICCS0401"),
        ("burglary_rate", "ICCS0501"),
        ("theft_rate", "ICCS0502"),
        ("fraud_rate", "ICCS0701"),
        ("cyber_rate", "ICCS0903"),
        ("drug_rate", "ICCS0601"),
    ]
    for nc in NATIONAL_COMPARATORS_2022:
        iso3 = str(nc["country_iso"])
        yr = int(nc["year"])
        src = str(nc["source"])
        lic = str(nc["license"])
        for field, iccs_code in comp_map:
            mid = f"CM:{iso3}:{iccs_code}:{yr}"
            if ("CrimeMetric", mid) in gb.key_to_id:
                continue
            cm_nid = gb.add_node(
                "CrimeMetric",
                mid,
                {
                    "metric_id": mid,
                    "jurisdiction_id": iso3,
                    "jurisdiction_level": "Country",
                    "year": yr,
                    "iccs_code": iccs_code,
                    "rate_per_100k": float(nc[field]),
                    "metric_basis": "police_recorded",
                },
                source=src,
                license_id=lic,
            )
            gb.add_edge(country_ids[iso3], cm_nid, "HAS_CRIME_METRIC", src, lic)
            gb.add_edge(cm_nid, iccs_ids[iccs_code], "TRACKS_CATEGORY", src, lic)

        fid = f"FUNNEL:{iso3}:{yr}"
        f_nid = gb.add_node(
            "JusticeFunnel",
            fid,
            {
                "funnel_id": fid,
                "jurisdiction_id": iso3,
                "jurisdiction_level": "Country",
                "year": yr,
                "ipc_rate_per_100k": float(nc["ipc_rate_per_100k"]),
                "sll_rate_per_100k": float(nc["sll_rate_per_100k"]),
                "cybercrime_rate_per_100k": float(nc["cyber_rate"]),
                "chargesheeting_rate_pct": float(nc["chargesheeting_rate_pct"]),
                "court_pendency_rate_pct": float(nc["court_pendency_rate_pct"]),
                "conviction_rate_pct": float(nc["conviction_rate_pct"]),
                "suicide_rate_per_100k": float(nc["suicide_rate_per_100k"]),
                "accidental_death_rate_per_100k": float(nc["accidental_death_rate_per_100k"]),
            },
            source=src,
            license_id=lic,
        )
        gb.add_edge(country_ids[iso3], f_nid, "HAS_JUSTICE_FUNNEL", src, lic)

        pmid = f"PRIS:{iso3}:{yr}"
        if ("PrisonMetric", pmid) not in gb.key_to_id:
            p_nid = gb.add_node(
                "PrisonMetric",
                pmid,
                {
                    "prison_metric_id": pmid,
                    "jurisdiction_id": iso3,
                    "jurisdiction_level": "Country",
                    "year": yr,
                    "prisoners_per_100k": float(nc["prisoners_per_100k"]),
                    "official_capacity": int(nc["official_capacity"]),
                    "actual_inmates": int(nc["actual_inmates"]),
                    "occupancy_rate_pct": float(nc["occupancy_rate_pct"]),
                    "undertrial_share_pct": float(nc["undertrial_share_pct"]),
                },
                source=src,
                license_id=lic,
            )
            gb.add_edge(country_ids[iso3], p_nid, "HAS_PRISON_METRIC", src, lic)

    # 9. Indian Subnational Hierarchy (6 Zonal Councils + 36 States/UTs) + Spatial :BORDERS + NCRB Funnels/Prisons
    zone_ids: dict[str, int] = {}
    for zid, zname in INDIA_ZONES:
        znid = gb.add_node(
            "AdminRegion",
            zid,
            {
                "region_id": zid,
                "name": zname,
                "region_type": "Zone",
                "country_iso": "IND",
            },
            source="LGD:India",
            license_id="GODL-India",
        )
        zone_ids[zid] = znid
        gb.add_edge(znid, country_ids["IND"], "IN_COUNTRY", "LGD:India", "GODL-India")

    state_ids: dict[str, int] = {}
    for (
        rid, lgd, sname, rtype, zid, pop_m,
        ipc_r, sll_r, hom_r, cyb_r, cs_pct, pend_pct, conv_pct,
        p_occ, ut_pct, suic_r,
    ) in INDIA_STATES_NCRB_2022:
        snid = gb.add_node(
            "AdminRegion",
            rid,
            {
                "region_id": rid,
                "lgd_code": lgd,
                "name": sname,
                "region_type": rtype,
                "country_iso": "IND",
                "population_millions": pop_m,
            },
            source="LGD:India",
            license_id="GODL-India",
        )
        state_ids[rid] = snid
        gb.add_edge(snid, zone_ids[zid], "IN_ZONE", "LGD:India", "GODL-India")
        gb.add_edge(snid, country_ids["IND"], "IN_COUNTRY", "LGD:India", "GODL-India")

        # State-level homicide & cybercrime ICCS metrics
        for iccs_code, rate_val in [("ICCS0101", hom_r), ("ICCS0903", cyb_r)]:
            mid = f"CM:{rid}:{iccs_code}:2022"
            cm_nid = gb.add_node(
                "CrimeMetric",
                mid,
                {
                    "metric_id": mid,
                    "jurisdiction_id": rid,
                    "jurisdiction_level": "AdminRegion",
                    "year": 2022,
                    "iccs_code": iccs_code,
                    "rate_per_100k": rate_val,
                    "metric_basis": "police_recorded",
                },
                source="NCRB:data.gov.in",
                license_id="GODL-India",
            )
            gb.add_edge(snid, cm_nid, "HAS_CRIME_METRIC", "NCRB:data.gov.in", "GODL-India")
            gb.add_edge(cm_nid, iccs_ids[iccs_code], "TRACKS_CATEGORY", "NCRB:data.gov.in", "GODL-India")

        fid = f"FUNNEL:{rid}:2022"
        fnid = gb.add_node(
            "JusticeFunnel",
            fid,
            {
                "funnel_id": fid,
                "jurisdiction_id": rid,
                "jurisdiction_level": "AdminRegion",
                "year": 2022,
                "ipc_rate_per_100k": ipc_r,
                "sll_rate_per_100k": sll_r,
                "total_cognizable_rate_per_100k": round(ipc_r + sll_r, 2),
                "cybercrime_rate_per_100k": cyb_r,
                "chargesheeting_rate_pct": cs_pct,
                "court_pendency_rate_pct": pend_pct,
                "conviction_rate_pct": conv_pct,
                "suicide_rate_per_100k": suic_r,
            },
            source="NCRB:data.gov.in",
            license_id="GODL-India",
        )
        gb.add_edge(snid, fnid, "HAS_JUSTICE_FUNNEL", "NCRB:data.gov.in", "GODL-India")

        pmid = f"PRIS:{rid}:2022"
        pnid = gb.add_node(
            "PrisonMetric",
            pmid,
            {
                "prison_metric_id": pmid,
                "jurisdiction_id": rid,
                "jurisdiction_level": "AdminRegion",
                "year": 2022,
                "occupancy_rate_pct": p_occ,
                "undertrial_share_pct": ut_pct,
            },
            source="NCRB:data.gov.in",
            license_id="GODL-India",
        )
        gb.add_edge(snid, pnid, "HAS_PRISON_METRIC", "NCRB:data.gov.in", "GODL-India")

    # Symmetric land-border spatial contiguity (:BORDERS)
    for a, b in INDIA_STATE_BORDERS:
        gb.add_edge(state_ids[a], state_ids[b], "BORDERS", "LGD:India", "GODL-India")
        gb.add_edge(state_ids[b], state_ids[a], "BORDERS", "LGD:India", "GODL-India")

    hierarchies = [
        {"name": "iccs_offence_hierarchy", "label": "ICCSCategory", "edge_type": "IS_A", "direction": "outgoing"},
        {"name": "india_zonal_hierarchy", "label": "AdminRegion", "edge_type": "IN_ZONE", "direction": "outgoing"},
    ]

    meta = write_sgsnap(
        out_path=SNAP_OUT,
        tenant="crime-justice",
        nodes=gb.nodes,
        edges=gb.edges,
        hierarchies=hierarchies,
        queries_file=QUERIES_FILE if QUERIES_FILE.exists() else None,
    )
    return meta


if __name__ == "__main__":
    info = build_kg()
    print(
        f"Built {info['path']} ({info['bytes']:,} bytes, sha256={info['sha256'][:16]}...): "
        f"{info['node_count']:,} nodes, {info['edge_count']:,} edges across {len(info['labels'])} labels."
    )
