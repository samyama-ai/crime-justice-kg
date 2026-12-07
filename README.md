# Crime, Statutory Crosswalk & Criminal-Justice Funnel Knowledge Graph (`crime-justice-kg`)

Multi-jurisdiction crime, **`IPC 1860` ↔ `BNS 2023` ↔ `UNODC ICCS` statutory crosswalk**, counting-methodology & victimization dark-figure provenance, subnational spatial contiguity, and police-to-court-to-prison conservation funnel knowledge graph built for [Samyama Graph](https://github.com/samyama-ai/samyama-graph).

<a href="LICENSE"><img src="https://img.shields.io/badge/code_license-Apache_2.0-blue" alt="Code License"></a>
<a href="DATA-LICENSES.md"><img src="https://img.shields.io/badge/data-GODL--India_%7C_CC--BY--4.0_%7C_US--PD_%7C_OGL--3.0-success" alt="Data Licenses"></a>

---

## Why a Graph (and Not a Flat Crime-Rate Spreadsheet)?

Comparing raw crime tables across years or countries in flat SQL/spreadsheets breaks on **five structural graph problems** that `crime-justice-kg` models explicitly:

1. **Non-Bijective Criminal-Law Evolution (`IPC 1860` → `BNS 2023` & `CrPC` → `BNSS`):** India's July 2024 criminal-code reform is many-to-many — sections split (`IPC 302` → `BNS 103(1)` murder + `BNS 103(2)` mob lynching; `IPC 304A` → `BNS 106(1)` + `106(2)` hit-and-run; `IPC 379` → `BNS 303` theft + `BNS 304` snatching), merged (`BNS 310` dacoity, `BNS 191` rioting, `BNS 331` house-breaking), added net-new syndicate offences (`BNS 111` organized crime), and mandated Zero-FIR / forensic visits (`BNSS 173`, `BNSS 176(3)`).
2. **Cross-Jurisdiction Behavioural Ontology (`UNODC ICCS v1.0` 4-Level `OEH` Tree + `64d` `HNSW` Vectors):** Bridges Indian (`IPC`/`BNS`/`IT Act`/`NDPS`/`POCSO`/`PMLA`), US (`18 U.S.C.` / `FBI NIBRS`), UK (`Fraud Act` / `Computer Misuse Act` / `Theft Act`), and 32 European (`Eurostat`) offence categories onto a shared 4-level behavioural hierarchy.
3. **Counting Rules & "Dark Figure" Epistemic Nodes:** Exposes India NCRB's *Principal Offence Rule* (`cap = 1` offence per FIR) vs. US FBI *NIBRS* (`cap = 10` offences per incident) and pairs police-recorded rates with household victimization surveys (`US BJS NCVS`, `UK ONS CSEW`) showing `87–91%` of cyber/fraud goes unreported to police.
4. **Police → Court Pendency → Prison Undertrial Conservation Funnel & Interstate `:BORDERS` Spillover:** Connects FIR rates, chargesheeting, `85–95%` trial-court pendency, conviction rates, prison overcrowding, undertrial remand shares, and ADSI suicide rates across all **36 Indian States & UTs** (`:BORDERS` contiguity graph) and **43 countries**.
5. **Zero-Touch Multi-KG Federation:** Merges directly with **`legal-judgments-graph-kg`** on `Act.name` (linking police/court funnels to Supreme Court precedent) and with **`health-determinants-kg` / `mental-health-kg` / `surveillance-kg`** on `Country.iso_code`.

---

## Schema Diagram

```mermaid
flowchart LR
    Case["(:Case)<br/>legal-judgments-kg"] -. "CITES {section}" .-> Act["(:Act)<br/>name, act_code"]
    SecOld["(:StatuteSection)<br/>IPC / CrPC"] -- "PART_OF_ACT" --> Act
    SecOld -- "SUCCEEDED_BY<br/>{exact|split|merged}" --> SecNew["(:StatuteSection)<br/>BNS / BNSS / SLL / US / UK"]
    SecNew -- "PART_OF_ACT" --> Act
    SecOld -- "MAPS_TO_ICCS" --> ICCS["(:ICCSCategory)<br/>4-Level UNODC ICCS Tree"]
    SecNew -- "MAPS_TO_ICCS" --> ICCS
    ICCS -- "IS_A (OEH)" --> ICCS

    State["(:AdminRegion)<br/>36 Indian States/UTs"] -- "BORDERS" --> State
    State -- "IN_ZONE (OEH)" --> Zone["(:AdminRegion)<br/>6 Zonal Councils"]
    State -- "IN_COUNTRY" --> Country["(:Country)<br/>43 Countries · iso_code"]

    Country -- "USES_COUNTING_RULE" --> Method["(:CountingMethodology)<br/>Principal vs Multi-Offence"]
    Country -- "HAS_VICTIMIZATION_METRIC" --> Vict["(:VictimizationSurveyMetric)<br/>NCVS / CSEW Dark Figure"]
    Vict -- "CALIBRATES_DARK_FIGURE" --> ICCS

    Country -- "HAS_CRIME_METRIC" --> CM["(:CrimeMetric)<br/>2021-2022 per 100k"]
    State -- "HAS_CRIME_METRIC" --> CM
    CM -- "TRACKS_CATEGORY" --> ICCS

    Country -- "HAS_JUSTICE_FUNNEL" --> JF["(:JusticeFunnel)<br/>Chargesheet · Pendency · Conviction"]
    State -- "HAS_JUSTICE_FUNNEL" --> JF
    Country -- "HAS_PRISON_METRIC" --> PM["(:PrisonMetric)<br/>Capacity · Occupancy · Undertrial %"]
    State -- "HAS_PRISON_METRIC" --> PM
    Country -- "HAS_SOCIOECONOMIC_CONTEXT" --> SE["(:SocioeconomicContext)<br/>World Bank WDI"]
```

---

## Quick Start

### 1. Rebuild Snapshot from Live Open Feeds & Run All 25 Validation Gates

```bash
python3 scripts/validate_kg.py
```

`scripts/validate_kg.py`:
1. Pulls live `CC-BY-4.0` Eurostat (`crim_off_cat`, `crim_pris_cap`) and World Bank WDI JSON feeds (cached with SHA-256 manifest in `data/raw/`).
2. Assembles `data/snapshots/crime-justice.sgsnap` with digest-bound `queries/crime-justice.sgqueries`.
3. Verifies `100%` per-node and per-edge `provenance`, `source`, and `license` attributes (`KG-04` & `TRUST-03`).
4. Loads the snapshot into `SamyamaClient.embedded()`, verifies `64d` `HNSW` cross-jurisdiction statutory vector search, and executes all **25 showcase Cypher queries**.

### 2. Import `.sgsnap` into a Running Samyama Graph Server

```bash
curl -X POST http://localhost:8080/api/tenants \
  -H 'Content-Type: application/json' \
  -d '{"id":"crime-justice","name":"Crime & Criminal Justice KG"}'

curl -X POST http://localhost:8080/api/tenants/crime-justice/snapshot/import \
  -F "file=@data/snapshots/crime-justice.sgsnap"
```

### 3. Federate with `legal-judgments-graph-kg` and `health-determinants-kg`

Load into a shared tenant using `--dedup-keys "Act.name,Country.iso_code"` to traverse continuously from **Supreme Court Judgments → `IPC 1860` → `BNS 2023` → `UNODC ICCS` → 43-Country Crime/Prison Funnels → World Bank Health & Socio-Economic Determinants**.

---

## Data Sources & Licenses (`100%` Redistributable)

See **[`DATA-LICENSES.md`](DATA-LICENSES.md)** and **[`DATASET_CARD.md`](DATASET_CARD.md)** for full attribution and `TRUST-03` audit notes (including the explicit exclusion of non-commercial `dataunodc.un.org` tables).
