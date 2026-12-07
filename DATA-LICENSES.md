# Data Licenses & Provenance Audit (`crime-justice-kg`)

Every dataset, statutory act, classification taxonomy, and statistical indicator included in `crime-justice-kg` (`data/snapshots/crime-justice.sgsnap`) has been audited under `TRUST-03` and `KG-04` so that **100% of published nodes and edges are freely redistributable** for both academic and commercial use with proper attribution.

> **Explicit Non-Commercial Exclusion (`TRUST-03`):** Empirical statistical CSV tables hosted on the **UNODC Data Portal (`dataunodc.un.org`)** are governed by standard United Nations Website Terms of Use (*"personal, non-commercial use; no right to redistribute without express written permission"*). Just as WHO GHO rows are excluded from the redistributable `health-determinants-kg` snapshot, **raw `dataunodc.un.org` statistical tables are excluded from `crime-justice-kg`**. Instead, `crime-justice-kg` uses the open **UNODC ICCS v1.0 classification code structure** paired directly with commercially redistributable primary national/regional feeds (**GODL-India**, **Eurostat `CC-BY-4.0`**, **US Federal Public Domain**, **UK `OGL-UK-3.0`**, **Australia ABS `CC-BY-4.0`**, and **World Bank WDI `CC-BY-4.0`**).

---

## Upstream Sources & Verified Licenses

| # | Resource | Publisher | URL | License | Commercial Redistribution | What `crime-justice-kg` Uses |
|---|---|---|---|---|---|---|
| 1 | **Eurostat Crime & Criminal Justice (`crim_off_cat`, `crim_pris_cap`)** | Eurostat (European Commission) | https://ec.europa.eu/eurostat/web/crime/database | **CC-BY-4.0** | Permitted with attribution | Police-recorded offence rates per 100k natively coded across 25 `UNODC ICCS` categories and official vs. actual prison capacity across 40+ European jurisdictions (`2019–2023`) |
| 2 | **World Bank World Development Indicators (`WDI`)** | World Bank Group | https://datacatalog.worldbank.org/public-licenses | **CC-BY-4.0** | Permitted with attribution | Intentional homicides per 100k (`VC.IHR.PSRC.P5`), GDP per capita PPP, Gini index, youth unemployment, urbanization, and population across 45+ countries (`2019–2023`) |
| 3 | **NCRB Open Datasets on `data.gov.in` (*Crime in India*, *Prison Statistics India*, *ADSI*)** | National Crime Records Bureau (MHA) via Open Government Data Platform India | https://www.data.gov.in/ | **GODL-India** (Government Open Data License – India) | Permitted with attribution (no endorsement implied) | All 36 Indian State/UT cognizable IPC & SLL recorded crime rates, cybercrime rates, police chargesheeting / trial-court pendency / conviction funnel, undertrial & prison occupancy, and ADSI suicide/accidental-mortality rates |
| 4 | **Local Government Directory (`LGD`) & Census of India Admin Codes** | Ministry of Panchayati Raj / Census of India | https://lgdirectory.gov.in/ | **GODL-India** | Permitted with attribution | Canonical Indian State/UT `ISO-3166-2:IN` & `LGD` identifiers, zonal groupings, and interstate land-border contiguity (`:BORDERS`) |
| 5 | **Acts of Parliament of India (`IPC 1860`, `BNS 2023`, `CrPC 1973`, `BNSS 2023`, `IT Act 2000`, `NDPS`, `POCSO`, `Arms Act`, `Dowry Prohibition`, `SC/ST PoA`) & BPR&D `IPC <-> BNS` Concordance** | Parliament of India (India Code) & BPR&D (MHA) | https://www.indiacode.nic.in/ | **Public Domain** (Indian Copyright Act 1957, s. 52(1)(q)) / **GODL-India** | Unrestricted / Permitted | `:Act` and `:StatuteSection` definitions plus many-to-many `:SUCCEEDED_BY` (`exact`, `split`, `merged`, `new_offence`, `omitted`) criminal-law transition edges |
| 6 | **US FBI Crime Data Explorer (`NIBRS` / Summary UCR) & BJS `NCVS` / Prisoners** | US Department of Justice (FBI & Bureau of Justice Statistics) | https://cde.ucr.cjis.gov/ · https://bjs.ojp.gov/ | **US Federal Public Domain** (`17 U.S.C. § 105`) | Unrestricted | US national crime rates, multi-offence NIBRS counting methodology, `NCVS` household victimization vs. police-reporting dark-figure ratios, and correctional occupancy |
| 7 | **UK ONS / Home Office Recorded Crime & `CSEW`** | UK Office for National Statistics & Home Office | https://www.ons.gov.uk/ | **Open Government Licence v3.0 (`OGL-UK-3.0`)** | Permitted (`CC-BY` compatible) | England & Wales police-recorded offence rates, per-victim counting rules, `CSEW` victimization dark-figure ratios, and prison occupancy |
| 8 | **Australian Bureau of Statistics (`ABS`) Recorded Crime & Prisoners** | Australian Bureau of Statistics | https://www.abs.gov.au/ | **CC-BY-4.0** | Permitted with attribution | Australian national recorded crime (`ANZSOC -> ICCS`) and remand/sentenced prison capacity indicators |
| 9 | **UNODC `ICCS v1.0` Classification Hierarchy** | UNODC / UN Statistical Commission | https://www.unodc.org/unodc/en/data-and-analysis/statistics/iccs.html | **Open International Statistical Classification** | Code taxonomy open | 4-level behavioural offence hierarchy (`01`..`11`) used as the `OEH` `IS_A` cross-jurisdiction alignment spine |

---

## Per-Node & Per-Edge Provenance Stamps (`KG-04`)

Every node and edge in `crime-justice.sgsnap` carries:
- `provenance`: `"public-primary"` (`0` synthetic nodes or fabricated metrics)
- `source`: upstream agency/registry identifier (`"Eurostat:crim_off_cat"`, `"WorldBank:WDI"`, `"NCRB:data.gov.in"`, `"IndiaCode:BPR&D"`, `"US-DOJ:FBI-BJS"`, `"UK-ONS:CSEW"`, `"AU-ABS"`, `"UNODC:ICCS-v1.0"`)
- `license`: SPDX / canonical licence identifier (`"CC-BY-4.0"`, `"GODL-India"`, `"US-Public-Domain"`, `"OGL-UK-3.0"`, `"IN-Statutory-Public-Domain"`)
