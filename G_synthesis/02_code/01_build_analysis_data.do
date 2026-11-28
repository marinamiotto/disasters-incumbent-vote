* =============================================================================
* 01_build_analysis_data.do
* Builds the analysis datasets from the frozen final dataset (stage 9 output),
* the risk-of-bias ratings (stage 10) and the overlap groups.
* Called by 00_master.do (globals $data, $out).
* =============================================================================

* -----------------------------------------------------------------------------
* 1. Final dataset: sheet "Extraction", read by column letter
*    (row 1 = headers; values of the formula columns are read as computed)
* -----------------------------------------------------------------------------
import excel using "$data/raw/FINAL_DATASET_resolved.xlsx", ///
    sheet("Extraction") cellrange(A2) allstring clear

rename (A B D E G H K L M N O P Q R S T Y AA AC AM AN AO AP AQ AT AY AZ BA BC) ///
       (study estno_s authors year_s pubtype peer_s country gov_level        ///
        elec_level elec_date use hazard_family hazard_type event_date        ///
        months_raw exposure method units_s postctrl_s direction significance ///
        tab_no tab_col page extractor es_s se_s goes_to human_s)

keep study estno_s authors year_s pubtype peer_s country gov_level elec_level ///
     elec_date use hazard_family hazard_type event_date months_raw exposure  ///
     method units_s postctrl_s direction significance tab_no tab_col page    ///
     extractor es_s se_s goes_to human_s

foreach v of varlist _all {
    replace `v' = strtrim(`v')
}
drop if study == ""

* numeric versions (real() returns double; an empty cell becomes missing)
gen int    estno          = real(estno_s)
gen int    year           = real(year_s)
gen byte   peer           = real(peer_s)
gen double units          = real(units_s)
gen byte   postctrl       = real(postctrl_s)
gen double es             = real(es_s)
gen double se             = real(se_s)
gen byte   human_reviewed = real(human_s)
drop estno_s year_s peer_s units_s postctrl_s es_s se_s human_s

label var es "Effect on incumbent vote share (pp)"
label var se "Standard error (pp)"

* -----------------------------------------------------------------------------
* 2. Checks against the frozen dataset (stop if the file was changed)
* -----------------------------------------------------------------------------
assert _N == 96
isid study estno
assert inlist(use, "Y", "N")
assert inlist(goes_to, "meta-analysis", "SWiM")
assert human_reviewed == 1
count if use == "Y" & goes_to == "meta-analysis"
assert r(N) == 47
count if use == "Y" & goes_to == "SWiM"
assert r(N) == 30
assert !missing(es, se) & se > 0 if use == "Y" & goes_to == "meta-analysis"
assert inlist(gov_level, "local", "regional", "national")
assert inlist(peer, 0, 1)

* -----------------------------------------------------------------------------
* 3. Coded variables
* -----------------------------------------------------------------------------
* hazard family, in the EM-DAT order (forest plot is ordered by it)
gen byte hazfam = .
replace hazfam = 1 if hazard_family == "geophysical"
replace hazfam = 2 if hazard_family == "meteorological"
replace hazfam = 3 if hazard_family == "hydrological"
replace hazfam = 4 if hazard_family == "climatological"
replace hazfam = 5 if hazard_family == "several"
assert !missing(hazfam)
label define hazfam 1 "Geophysical" 2 "Meteorological" 3 "Hydrological" ///
                    4 "Climatological" 5 "Several hazards"
label values hazfam hazfam
label var hazfam "Hazard family"

* level of the incumbent office (exploratory subgroups)
gen byte gov = .
replace gov = 1 if gov_level == "local"
replace gov = 2 if gov_level == "regional"
replace gov = 3 if gov_level == "national"
label define gov 1 "Local" 2 "Regional" 3 "National"
label values gov gov
label var gov "Incumbent office level"

* months from event to election (pre-specified moderator).
* Reported as one number, or as a range for panels of many events
* ("0-6", "1 to 3"): a range is coded at its midpoint. Not reported:
* the estimate is left out of the timing analysis only (protocol).
gen str40 m_s = subinstr(months_raw, " to ", "-", .)
gen double months = real(m_s)
gen double m_lo = real(substr(m_s, 1, strpos(m_s, "-") - 1)) if strpos(m_s, "-") > 0
gen double m_hi = real(substr(m_s, strpos(m_s, "-") + 1, .))  if strpos(m_s, "-") > 0
gen byte months_range = !missing(m_lo, m_hi)
replace months = (m_lo + m_hi) / 2 if months_range
assert !missing(months) if m_s != ""
label var months "Months from event to election (midpoint if a range)"

* within 12 months (descriptive comparison if fewer than 10 studies);
* a range counts only if it lies entirely on one side of 12 months
gen byte within12 = .
replace within12 = 1 if !months_range & months <= 12
replace within12 = 0 if !months_range & months > 12 & !missing(months)
replace within12 = 1 if months_range & m_hi <= 12
replace within12 = 0 if months_range & m_lo > 12
label define within12 0 "More than 12 months" 1 "Within 12 months"
label values within12 within12
drop m_s m_lo m_hi

* study label for plots: first author (et al.), year, study ID, estimate no.
gen str80 author1 = authors
replace author1 = substr(authors, 1, strpos(authors, ",") - 1) if strpos(authors, ",") > 0
replace author1 = author1 + " et al." if strpos(authors, ";") > 0
gen str120 studylab = author1 + " " + string(year) + " [" + study + "]"
replace studylab = author1 + " [" + study + "]" if missing(year)

* -----------------------------------------------------------------------------
* 4. Risk of bias (stage 10): overall ROBINS-E judgement per study
* -----------------------------------------------------------------------------
capture confirm file "$data/raw/robins_e_final.csv"
if _rc {
    display as error "robins_e_final.csv not found in 01_data/raw."
    display as error "The synthesis is run only after stage 10 is complete."
    exit 601
}
preserve
    import delimited using "$data/raw/robins_e_final.csv", varnames(1) ///
        stringcols(_all) clear
    keep study rob_overall
    replace study = strtrim(study)
    replace rob_overall = strtrim(rob_overall)
    isid study
    tempfile rob
    save `rob'
restore
merge m:1 study using `rob', assert(match) nogenerate

gen byte rob = .
replace rob = 1 if rob_overall == "low"
replace rob = 2 if rob_overall == "some concerns"
replace rob = 3 if rob_overall == "high"
replace rob = 4 if rob_overall == "very high"
assert !missing(rob)
label define rob 1 "Low" 2 "Some concerns" 3 "High" 4 "Very high"
label values rob rob
label var rob "Overall risk of bias (ROBINS-E)"

* -----------------------------------------------------------------------------
* 5. One estimate per independent sample, in both syntheses (protocol,
*    extractor rules and synthesis plan): when several studies analyse the
*    same disaster, the same election and overlapping units, or reanalyse
*    the same data, each synthesis keeps the study with the lowest overall
*    risk of bias, then the most units (skipped if a candidate does not
*    report its units), then the peer-reviewed one, then the longer span of
*    elections, then the more recent one. The rule is applied within the
*    meta-analysis and within the SWiM synthesis separately: groups A-D are
*    meta-analysis groups, E-K SWiM groups (overlap_groups.csv, agreed by the
*    group). A study of one synthesis that overlaps a study of the other is
*    kept in both and the pair is listed in the report.
* -----------------------------------------------------------------------------
gen byte in_meta = use == "Y" & goes_to == "meta-analysis"
gen byte in_swim = use == "Y" & goes_to == "SWiM"

preserve
    import delimited using "$data/raw/overlap_groups.csv", varnames(1) ///
        stringcols(_all) clear
    keep overlap_group study estno units_study
    gen int estno_n = real(estno)
    drop estno
    rename estno_n estno
    gen double units_study_n = real(units_study)
    drop units_study
    rename units_study_n units_study
    isid study estno
    tempfile ovl
    save `ovl'
restore
merge 1:1 study estno using `ovl', keep(master match) assert(master match) nogenerate
assert use == "Y" if overlap_group != ""
* a group never mixes the two syntheses
bysort overlap_group: egen byte _mixsyn = sd(in_meta)
assert _mixsyn == 0 | missing(_mixsyn) if overlap_group != ""
drop _mixsyn

* span of elections covered (years), from the first and last year in elec_date
gen int _y1 = real(regexs(1)) if regexm(elec_date, "^([0-9][0-9][0-9][0-9])")
gen int _y2 = real(regexs(1)) if regexm(elec_date, "([0-9][0-9][0-9][0-9])[^0-9]*$")
gen int elec_span = cond(missing(_y1, _y2), 0, _y2 - _y1)
drop _y1 _y2

* sort keys: lower risk of bias first; then more units, but only when every
* lowest-risk candidate of the group reports its units (otherwise the
* criterion is skipped); then peer-reviewed; then longer span; then more
* recent; then study id (never reached in practice)
bysort overlap_group: egen byte _robmin = min(rob)
gen byte _candmiss = overlap_group != "" & rob == _robmin & missing(units_study)
bysort overlap_group: egen byte _anymiss = max(_candmiss)
gen double key_units = cond(_anymiss == 1 | missing(units_study), 0, -units_study)
gen byte   key_peer  = -peer
gen int    key_span  = -elec_span
gen int    key_year  = -year
bysort overlap_group (rob key_units key_peer key_span key_year study): ///
    gen str10 overlap_winner = study[1] if overlap_group != ""
drop _robmin _candmiss _anymiss

gen byte drop_overlap = overlap_group != "" & study != overlap_winner
gen str13 synthesis = cond(in_meta, "meta-analysis", cond(in_swim, "SWiM", ""))

preserve
    keep if overlap_group != ""
    keep overlap_group synthesis study estno studylab rob units_study peer ///
         elec_span year overlap_winner drop_overlap
    order overlap_group synthesis study estno studylab rob units_study peer ///
          elec_span year overlap_winner drop_overlap
    sort overlap_group study estno
    export delimited using "$out/overlap_decisions.csv", replace
    list, sepby(overlap_group) noobs abbreviate(14)
restore

* -----------------------------------------------------------------------------
* 6. Independent samples within a study (shifting unit of analysis,
*    Cooper 1998; SAGE Ch32 "Identifying independent samples").
*    Several estimates of one study computed on the same units (e.g. one
*    per election or per hazard) are not independent: counted separately
*    they understate the pooled standard error and let the study weigh in
*    proportion to the number of its estimates. For the pooled analyses the
*    estimates of one sample are therefore combined into one row:
*      es = mean of the estimates
*      se = mean of the standard errors
*    i.e. the estimates are treated as perfectly correlated (the correlation
*    is not reported by any study; this choice never claims more precision
*    than the single estimates had). The estimate-level file is kept for the
*    three-level model (MAER-Net) and for the hazard-by-hazard display.
*    Default: all meta-analysis rows of a study are one sample. Exceptions
*    (rows of the same study computed on disjoint units) are listed in
*    same_sample_exceptions.csv.
* -----------------------------------------------------------------------------
egen study_id = group(study)
label var study_id "Study (numeric id)"
gen int est_id = _n
label var est_id "Estimate (numeric id)"

preserve
    import delimited using "$data/raw/same_sample_exceptions.csv", ///
        varnames(1) stringcols(_all) clear
    keep study estno sample
    gen int estno_n = real(estno)
    drop estno
    rename estno_n estno
    isid study estno
    tempfile exc
    save `exc'
restore
merge 1:1 study estno using `exc', keep(master match) assert(master match) nogenerate
assert in_meta if sample != ""
gen str60 sample_id = study if (in_meta | in_swim) & !drop_overlap
replace sample_id = study + " " + sample if sample != "" & in_meta & !drop_overlap
label var sample_id "Independent sample (study, or study + subsample)"

compress
save "$data/analysis_all.dta", replace

* 6a. estimate-level meta-analysis file (after the between-study overlap rule)
preserve
    keep if in_meta & !drop_overlap
    sort hazfam study estno
    save "$data/analysis_meta_estimates.dta", replace
    export delimited using "$data/analysis_meta_estimates.csv", replace
    display as result "Meta-analysis, estimate level: " _N " estimates"
restore

* 6b. sample-level meta-analysis file: one row per independent sample
preserve
    keep if in_meta & !drop_overlap
    bysort sample_id: gen int n_est = _N

    * descriptors that must be constant within a sample; where they are not,
    * the row is marked and left out of the corresponding analysis
    foreach v in hazfam gov peer rob within12 {
        bysort sample_id (`v'): gen byte _c_`v' = `v'[1] == `v'[_N]
    }
    bysort sample_id: egen double es_c     = mean(es)
    bysort sample_id: egen double se_c     = mean(se)
    bysort sample_id: egen double months_c = mean(months)
    bysort sample_id: egen byte   anym     = max(!missing(months))

    bysort sample_id (estno): keep if _n == 1
    replace es = es_c
    replace se = se_c
    replace months = cond(anym, months_c, .)
    replace hazfam   = 5 if !_c_hazfam
    replace gov      = . if !_c_gov
    replace within12 = . if !_c_within12
    assert _c_peer & _c_rob
    replace hazard_type = "several" if n_est > 1 & !_c_hazfam
    replace studylab = studylab + " (" + string(n_est) + " estimates combined)" if n_est > 1
    replace studylab = studylab + " (" + sample + ")" if sample != ""
    decode hazfam, gen(hazfamlab)
    label var hazfamlab "Hazard family"
    drop es_c se_c months_c anym _c_* estno
    label var es "Effect on incumbent vote share (pp); mean over the sample's estimates"
    label var se "Standard error (pp); mean over the sample's estimates"
    label var n_est "Estimates combined into this row"

    sort hazfam study sample_id
    save "$data/analysis_meta.dta", replace
    export delimited using "$data/analysis_meta.csv", replace
    display as result "Meta-analysis, sample level: " _N " independent samples"
    list study sample_id n_est es se hazfam rob if n_est > 1, noobs abbreviate(12)
restore

* SWiM: every other included estimate with Use = Y. Estimates dropped by the
* overlap rule stay in the file (drop_overlap = 1) for the SWiM table; the
* sign test and the plot use the independent samples (03_swim.do)
preserve
    keep if in_swim
    save "$data/analysis_swim.dta", replace
    export delimited using "$data/analysis_swim.csv", replace
    display as result "SWiM: " _N " estimates"
    count if !drop_overlap
    display as result "SWiM estimates kept after the overlap rule: " r(N)
restore
