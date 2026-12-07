// ============================================================================
// crime-justice-kg — Schema, Indexes & Cross-KG Federation Bridges
// 11 Node Labels · 14 Edge Types · Dual OEH Hierarchies · 64d HNSW Statutes
// ============================================================================

// --- Constraints & Property Indexes ---
CREATE INDEX ON :Country(iso_code);
CREATE INDEX ON :Country(iso2);
CREATE INDEX ON :AdminRegion(region_id);
CREATE INDEX ON :ICCSCategory(iccs_code);
CREATE INDEX ON :Act(name);
CREATE INDEX ON :Act(act_code);
CREATE INDEX ON :StatuteSection(section_id);
CREATE INDEX ON :CountingMethodology(method_id);
CREATE INDEX ON :CrimeMetric(metric_id);
CREATE INDEX ON :VictimizationSurveyMetric(survey_metric_id);
CREATE INDEX ON :JusticeFunnel(funnel_id);
CREATE INDEX ON :PrisonMetric(prison_metric_id);
CREATE INDEX ON :SocioeconomicContext(context_id);

// --- Vector Index (64d statutory semantic embeddings for cross-legal-system search) ---
// CREATE VECTOR INDEX statute_semantic_idx FOR (s:StatuteSection) ON (s.statute_vec) OPTIONS {dimensions: 64, similarity: 'cosine'};

// --- Node Labels ---
// 1. :Country                   {iso_code (ISO-3166-1 alpha-3, bridge -> health-determinants-kg), iso2, name, world_region, income_group, legal_tradition}
// 2. :AdminRegion               {region_id (e.g. IN-MH), lgd_code, name, region_type ("State"|"UT"|"Zone"), country_iso, population_millions}
// 3. :ICCSCategory              {iccs_code (e.g. "ICCS01", "ICCS0101"), name, level (1..3), division, behavioural_definition}
// 4. :Act                       {name (exact bridge -> legal-judgments-graph-kg), act_code, jurisdiction_iso, year_enacted, status ("active"|"repealed_replaced")}
// 5. :StatuteSection            {section_id (e.g. "IN:IPC:302", "IN:BNS:103(1)"), act_name, section_number, title, offence_summary, max_punishment, is_cognizable, is_bailable, statute_vec (64d)}
// 6. :CountingMethodology       {method_id, name, agency, counting_unit, multi_offence_rule, principal_offence_cap, comparability_warning}
// 7. :CrimeMetric               {metric_id, jurisdiction_id, year, rate_per_100k, raw_count, metric_basis ("police_recorded"), iccs_code}
// 8. :VictimizationSurveyMetric {survey_metric_id, country_iso, survey_name, year, offence_domain, survey_prevalence_per_100k, police_reported_share_pct, dark_figure_unreported_pct}
// 9. :JusticeFunnel             {funnel_id, jurisdiction_id, jurisdiction_level, year, ipc_rate_per_100k, sll_rate_per_100k, cybercrime_rate_per_100k, chargesheeting_rate_pct, court_pendency_rate_pct, conviction_rate_pct, suicide_rate_per_100k, accidental_death_rate_per_100k}
// 10. :PrisonMetric             {prison_metric_id, jurisdiction_id, year, prisoners_per_100k, official_capacity, actual_inmates, occupancy_rate_pct, undertrial_share_pct}
// 11. :SocioeconomicContext     {context_id, country_iso, year, gdp_pcap_ppp, gini_index, youth_unemployment_pct, urbanization_pct, population}

// --- Edge Types ---
// 1.  (:AdminRegion)-[:IN_COUNTRY]->(:Country)
// 2.  (:AdminRegion)-[:IN_ZONE]->(:AdminRegion)              // OEH geographic hierarchy
// 3.  (:AdminRegion)-[:BORDERS]->(:AdminRegion)              // Subnational spatial contiguity
// 4.  (:ICCSCategory)-[:IS_A]->(:ICCSCategory)               // OEH 4-level UNODC ICCS taxonomy
// 5.  (:Act)-[:ENACTED_IN]->(:Country)
// 6.  (:StatuteSection)-[:PART_OF_ACT]->(:Act)
// 7.  (:StatuteSection)-[:SUCCEEDED_BY {mapping_type, effective_date, change_note}]->(:StatuteSection)
// 8.  (:StatuteSection)-[:MAPS_TO_ICCS {alignment_fidelity}]->(:ICCSCategory)
// 9.  (:Country)-[:USES_COUNTING_RULE]->(:CountingMethodology)
// 10. (:Country|:AdminRegion)-[:HAS_CRIME_METRIC]->(:CrimeMetric)-[:TRACKS_CATEGORY]->(:ICCSCategory)
// 11. (:Country)-[:HAS_VICTIMIZATION_METRIC]->(:VictimizationSurveyMetric)-[:CALIBRATES_DARK_FIGURE]->(:ICCSCategory)
// 12. (:Country|:AdminRegion)-[:HAS_JUSTICE_FUNNEL]->(:JusticeFunnel)
// 13. (:Country|:AdminRegion)-[:HAS_PRISON_METRIC]->(:PrisonMetric)
// 14. (:Country)-[:HAS_SOCIOECONOMIC_CONTEXT]->(:SocioeconomicContext)
