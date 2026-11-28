* =============================================================================
* 02_meta_analysis.do
* Meta-analysis. Unit of analysis = independent sample (one row per study,
* or per disjoint subsample), as built in 01_build_analysis_data.do.
* Called by 00_master.do (globals $data, $out).
* Every pooled number is written to 03_output/results_table.csv so the
* second author's re-run can be compared line by line.
* =============================================================================

use "$data/analysis_meta.dta", clear
sort hazfam study sample_id
isid sample_id

count
local k = r(N)
egen byte _tagst = tag(study)
count if _tagst
local nstud = r(N)
display as result "Independent samples: `k'   Studies: `nstud'"

if `k' < 3 {
    display as error "Fewer than three poolable samples: SWiM only (protocol)."
    exit
}

* collector for the results table
capture program drop postmeta
program define postmeta
    args handle name
    post `handle' ("`name'") (r(N)) (r(theta)) (r(se)) (r(ci_lb)) (r(ci_ub)) ///
        (r(pi_lb)) (r(pi_ub)) (r(tau2)) (r(I2)) (r(Q)) (r(p_Q))
end

tempname H
postfile `H' str80 analysis int k double(theta se ci_lb ci_ub pi_lb pi_ub ///
    tau2 I2 Q p_Q) using "$out/results_table.dta", replace

* -----------------------------------------------------------------------------
* 1. Main analysis: random effects (REML), Hartung-Knapp-Sidik-Jonkman CI,
*    95% prediction interval; Q, I2, tau2 (L7; SAGE Ch32; protocol)
* -----------------------------------------------------------------------------
meta set es se, studylabel(studylab) eslabel("Effect (pp)") random(reml)

meta summarize, se(khartung) predinterval(95)
postmeta `H' "Main analysis: random effects, one row per independent sample"

* common-effect (fixed) estimate for comparison (SAGE Ch32: run both and
* discuss the difference; random effects remains the main model)
meta summarize, common
post `H' ("Comparison: common-effect model") (r(N)) (r(theta)) (r(se)) ///
    (r(ci_lb)) (r(ci_ub)) (.) (.) (.) (r(I2)) (r(Q)) (r(p_Q))

* forest plot ordered by hazard family (data sorted by hazfam), with the
* null line labelled as in the course do-file and a line at the pooled effect
meta forestplot _id hazfamlab _plot _esci _weight, se(khartung)             ///
    predinterval(95) crop(-20 20)                                            ///
    nullrefline(lwidth(medthick) favorsleft("Incumbent loses", size(small))  ///
        favorsright("Incumbent gains", size(small)))                         ///
    esrefline(lwidth(medthick))                                              ///
    xlabel(-20(10)20) bodyopts(size(small)) columnopts(hazfamlab, title("Hazard")) ///
    xsize(8.5) ysize(10)
graph export "$out/fig1_forest.png", replace width(2400)
graph export "$out/fig1_forest.pdf", replace

* -----------------------------------------------------------------------------
* 2. Pre-specified moderator: months from event to election.
*    Meta-regression only with at least 10 samples with a timing value;
*    otherwise descriptive comparison within vs beyond 12 months.
* -----------------------------------------------------------------------------
quietly count if !missing(months)
local n_m = r(N)
display as result "Samples with months to election: `n_m'"

if `n_m' >= 10 {
    meta regress months, se(khartung)
    matrix T = r(table)
    post `H' ("Meta-regression: slope per month (theta = slope)") (e(N)) ///
        (_b[months]) (_se[months]) (T[5,1]) (T[6,1]) (.) (.) (e(tau2)) ///
        (e(I2_res)) (.) (.)
    estat bubbleplot
    graph export "$out/fig2_bubble_months.png", replace width(2400)
    graph export "$out/fig2_bubble_months.pdf", replace
}
else {
    display as text "Fewer than 10 samples with timing: descriptive comparison only"
}
* descriptive comparison is shown in both cases (it is cheap and readable)
forvalues w = 1(-1)0 {
    quietly count if within12 == `w'
    if r(N) >= 2 {
        meta summarize if within12 == `w', se(khartung)
        postmeta `H' "Timing: `: label within12 `w''"
    }
}

* -----------------------------------------------------------------------------
* 3. Exploratory: level of the incumbent office, categories with >= 2 studies,
*    shown as subgroups; the between-group test printed by Stata is not used
* -----------------------------------------------------------------------------
egen byte _tagg = tag(gov study) if !missing(gov)
bysort gov: egen _nstud_gov = total(_tagg)
sort hazfam study sample_id

meta summarize if _nstud_gov >= 2 & !missing(gov), subgroup(gov) se(khartung)
meta forestplot if _nstud_gov >= 2 & !missing(gov), subgroup(gov) se(khartung) ///
    nullrefline(favorsleft("Incumbent loses") favorsright("Incumbent gains"))
graph export "$out/fig5_subgroups_office.png", replace width(2400)
graph export "$out/fig5_subgroups_office.pdf", replace

forvalues g = 1/3 {
    quietly count if gov == `g' & _nstud_gov >= 2
    if r(N) >= 2 {
        meta summarize if gov == `g', se(khartung)
        postmeta `H' "Office level: `: label gov `g''"
    }
}

* -----------------------------------------------------------------------------
* 4. Publication bias (SAGE Ch32; protocol): contour-enhanced funnel plot;
*    Egger's test and trim-and-fill only with at least 10 studies
* -----------------------------------------------------------------------------
meta funnelplot, contours(1 5 10)
graph export "$out/fig3_funnel.png", replace width(2400)
graph export "$out/fig3_funnel.pdf", replace

if `nstud' >= 10 {
    meta bias, egger
    local p_egger = cond(missing(r(p_bias)), r(p), r(p_bias))
    post `H' ("Egger test (theta = p-value of the test)") (`k') (`p_egger') ///
        (.) (.) (.) (.) (.) (.) (.) (.) (.)
    meta trimfill, funnel
    graph export "$out/fig4_trimfill.png", replace width(2400)
    graph export "$out/fig4_trimfill.pdf", replace
}
else {
    display as text "Fewer than 10 studies: no Egger test and no trim-and-fill"
}

* -----------------------------------------------------------------------------
* 5. Sensitivity analyses
* -----------------------------------------------------------------------------
* 5a. leave one study out (all samples of the study removed together)
levelsof study, local(studies) clean
foreach s of local studies {
    quietly count if study != "`s'"
    if r(N) >= 3 {
        quietly meta summarize if study != "`s'", se(khartung) predinterval(95)
        postmeta `H' "Leave out `s'"
    }
}

* 5b. excluding studies at high or very high overall risk of bias
*     (Session 19: re-run restricted to lower-risk studies)
quietly count if rob <= 2
if r(N) >= 3 {
    meta summarize if rob <= 2, se(khartung) predinterval(95)
    postmeta `H' "Excluding high and very high risk of bias"
}
else display as text "Fewer than three samples at low/some concerns: not run"

* 5c. peer-reviewed studies only (SAGE: published vs unpublished)
quietly count if peer == 1
if r(N) >= 3 {
    meta summarize if peer == 1, se(khartung) predinterval(95)
    postmeta `H' "Peer-reviewed studies only"
}
else display as text "Fewer than three peer-reviewed samples: not run"

drop _tagst _tagg _nstud_gov

* -----------------------------------------------------------------------------
* 6. Dependence checks on the estimate-level file (MAER-Net 2026)
*    6a. three-level model: estimates nested in studies (Wald CI)
*    6b. for contrast only: all estimates treated as independent, which
*        SAGE Ch32 warns understates the standard error
* -----------------------------------------------------------------------------
use "$data/analysis_meta_estimates.dta", clear
sort hazfam study estno
bysort study (estno): gen byte _nest = _N
replace studylab = studylab + " (" + hazard_type + ", " + elec_date + ")" if _nest > 1

meta multilevel es, relevels(study_id est_id) essevariable(se)
matrix T = r(table)
post `H' ("Check: three-level model, estimates within studies") (e(N)) ///
    (_b[_cons]) (_se[_cons]) (T[5,1]) (T[6,1]) (.) (.) (.) (.) (.) (.)

meta set es se, studylabel(studylab) eslabel("Effect (pp)") random(reml)
meta summarize, se(khartung) predinterval(95)
postmeta `H' "Contrast: all estimates as independent (not used for inference)"

* estimate-level forest plot by hazard family, for display only
meta forestplot, se(khartung) subgroup(hazfam)                               ///
    nullrefline(favorsleft("Incumbent loses") favorsright("Incumbent gains")) ///
    nooverall
graph export "$out/fig1b_forest_estimates_by_hazard.png", replace width(2400)
graph export "$out/fig1b_forest_estimates_by_hazard.pdf", replace

* -----------------------------------------------------------------------------
* 7. Results table
* -----------------------------------------------------------------------------
postclose `H'
use "$out/results_table.dta", clear
format theta se ci_lb ci_ub pi_lb pi_ub tau2 Q %9.3f
format I2 %6.1f
format p_Q %6.4f
list, noobs abbreviate(12) sep(0)
export delimited using "$out/results_table.csv", replace
