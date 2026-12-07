# Dataset Card for `crime-justice-kg`

## Dataset Summary

`crime-justice-kg` (`v1.0.0`) is an ontology-grounded, multi-jurisdiction **Crime, Statutory Crosswalk, Counting-Methodology & Criminal-Justice Funnel Knowledge Graph** built on [Samyama Graph](https://github.com/samyama-ai/samyama-graph).

Rather than flattening aggregate crime counts into an OLAP table, `crime-justice-kg` models the **five structural graph layers** required for valid cross-temporal and cross-national legal and criminological reasoning:

1. **Many-to-Many Statutory Succession & Cross-Jurisdiction Crosswalks:** Models India's July 1, 2024 transition from the `Indian Penal Code, 1860` (`IPC`) and `Code of Criminal Procedure, 1973` (`CrPC`) to the `Bharatiya Nyaya Sanhita, 2023` (`BNS`) and `Bharatiya Nagarik Suraksha Sanhita, 2023` (`BNSS`) — including section splits (`IPC 302` -> `BNS 103(1)` + `103(2)` mob lynching; `IPC 304A` -> `BNS 106(1)` + `106(2)` hit-and-run; `IPC 379` -> `BNS 303` + `304` snatching), consolidations (`BNS 310` dacoity, `BNS 191` rioting, `BNS 331` house-breaking), net-new codifications (`BNS 111` organized crime, `BNS 113` terrorist act), procedural mandates (`BNSS 173` Zero-FIR/e-FIR, `BNSS 176(3)` mandatory forensic visits), and behavioural crosswalks to **US Title 18 / FBI NIBRS**, **UK Criminal Statutes**, and the **4-level UNODC `ICCS v1.0` taxonomy**.
2. **Counting-Methodology & Victimization "Dark Figure" Epistemic Provenance:** Explicitly represents `(:Country)-[:USES_COUNTING_RULE]->(:CountingMethodology)` (`Principal Offence Rule` cap=1 in India NCRB vs. `Incident-Based` cap=10 in US FBI NIBRS vs. per-victim rules in UK Home Office) alongside household `:VictimizationSurveyMetric` nodes (`US BJS NCVS`, `UK ONS CSEW`) quantifying the unreported dark figure (`19%` for motor-vehicle theft up to `87–91%` for fraud & computer misuse).
3. **End-to-End Criminal Justice Conservation Funnel:** Connects police-recorded rates, chargesheeting efficiency, multi-year trial-court pendency (`85%+` cohorts), conviction rates, prison official vs. actual occupancy, undertrial remand shares, and NCRB *ADSI* suicide/accidental-death rates.
4. **Subnational Spatial Contiguity:** Models all 36 Indian States & Union Territories, 6 Zonal Councils (`:IN_ZONE` `OEH` hierarchy), and interstate land-border contiguity (`(:AdminRegion)-[:BORDERS]->(:AdminRegion)`) for corridor spillover analysis.
5. **Zero-Touch Cross-KG Federation (`ADR-019` / `SGAF`):** Shares verbatim `Act.name` identifiers with `legal-judgments-graph-kg` (bridging police/court funnels directly to Supreme Court judgments) and `Country.iso_code` (`ISO-3166-1 alpha-3`) with `health-determinants-kg`, `mental-health-kg`, `surveillance-kg`, and `health-systems-kg`.

## Licensing & Provenance (`TRUST-03` & `KG-04`)

- **Code License:** `Apache-2.0`
- **Data Redistribution Status:** **100% commercially & academically redistributable** (`GODL-India`, `CC-BY-4.0`, `US Federal Public Domain`, `OGL-UK-3.0`, and statutory public domain). Non-commercial `dataunodc.un.org` statistical CSV dumps are strictly excluded; see [`DATA-LICENSES.md`](DATA-LICENSES.md).
- **Provenance Stamps:** `100%` of nodes and edges carry `provenance = "public-primary"`, `source`, and `license` (`0` synthetic nodes).

## Intended Uses & Limitations

- **Intended Uses:** Cross-jurisdiction statutory alignment, longitudinal pre/post-2024 Indian criminal-law analytics, `OEH` hierarchical roll-up & `HNSW` semantic statute retrieval benchmarks, court/forensic backlog operations-research optimization, and federated socio-legal + public-health GraphRAG.
- **Methodological Guardrail:** Police-recorded offence rates (`:CrimeMetric`) reflect **both underlying incidence and citizen/institutional reporting propensity** and are governed by jurisdiction-specific counting rules (`:CountingMethodology`). Always join `:CountingMethodology` and `:VictimizationSurveyMetric` when comparing headline rates across countries or states.
