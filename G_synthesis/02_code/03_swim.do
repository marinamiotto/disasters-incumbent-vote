* =============================================================================
* 03_swim.do
* Synthesis without meta-analysis (SWiM; Campbell et al., 2020) for every
* included estimate that cannot be pooled: table, effect-direction plot
* ordered by risk of bias, two-sided sign test on the direction of effects.
* Vote counting by statistical significance is not used.
* Called by 00_master.do (globals $data, $out).
* =============================================================================

use "$data/analysis_swim.dta", clear

* direction of each estimate (as extracted, regardless of significance)
gen byte dir = .
replace dir =  1 if direction == "incumbent gains"
replace dir = -1 if direction == "incumbent loses"
replace dir =  0 if direction == "no effect reported"
assert !missing(dir)

* -----------------------------------------------------------------------------
* 1. SWiM table (one row per estimate, ordered by risk of bias), including
*    the estimates removed by the overlap rule (drop_overlap = 1)
* -----------------------------------------------------------------------------
sort rob study estno
export delimited study estno studylab country gov_level hazard_family    ///
    hazard_type exposure method months_raw direction significance        ///
    tab_no tab_col page rob_overall overlap_group drop_overlap            ///
    using "$out/swim_table.csv", replace

* -----------------------------------------------------------------------------
* Independent samples (protocol: unit of analysis = the independent sample in
* both syntheses). Estimates removed by the overlap rule are dropped; the
* estimates of one sample (same study, same units) give one direction, and a
* sample whose estimates disagree, or whose study reports no direction, is
* shown in the plot but left out of the sign test (Session 19: estimates of
* the same study are not independent).
* -----------------------------------------------------------------------------
keep if !drop_overlap
assert sample_id != ""
bysort sample_id: egen byte _dmin = min(dir)
bysort sample_id: egen byte _dmax = max(dir)
gen byte dir_sample = cond(_dmin == _dmax, _dmin, 9)
label define dir -1 "Incumbent loses" 0 "No direction reported" ///
                  1 "Incumbent gains" 9 "Estimates disagree"
label values dir dir_sample dir
drop _dmin _dmax

* -----------------------------------------------------------------------------
* 2. Sign test on the direction of effects (two-sided), one vote per sample
* -----------------------------------------------------------------------------
egen byte _tag = tag(sample_id)
keep if _tag
drop _tag

count
local nst = r(N)
count if dir_sample == 1
local gains = r(N)
count if dir_sample == -1
local losses = r(N)
count if inlist(dir_sample, 0, 9)
local other = r(N)
local n = `gains' + `losses'

display as result "SWiM samples: `nst'  gains: `gains'  losses: `losses'" ///
    "  no direction or disagreeing: `other'"

bitesti `n' `gains' 0.5
local p_sign = r(p)
cii proportions `n' `gains', exact
local share = r(proportion)
local lb    = r(lb)
local ub    = r(ub)

preserve
    clear
    set obs 1
    gen int samples          = `nst'
    gen int gains            = `gains'
    gen int losses           = `losses'
    gen int not_classifiable = `other'
    gen double share_gains   = `share'
    gen double share_lb      = `lb'
    gen double share_ub      = `ub'
    gen double p_sign_test   = `p_sign'
    list, noobs
    export delimited using "$out/swim_sign_test.csv", replace
restore

* -----------------------------------------------------------------------------
* 3. Effect-direction plot: one marker per independent sample, ordered by
*    risk of bias (low at the top), position = direction, colour = risk of
*    bias; the middle position holds samples with no reported direction
*    (dir 0) or with estimates pointing in different directions (dir 9)
* -----------------------------------------------------------------------------
sort rob study
gen int order = _N - _n + 1
forvalues i = 1/`=_N' {
    local lab = studylab[`i']
    local o   = order[`i']
    label define ordl `o' `"`lab'"', add
}
label values order ordl

gen double xpos = dir_sample
replace xpos = 0 if dir_sample == 9

local col1 "forest_green"
local col2 "gold"
local col3 "orange_red"
local col4 "maroon"
local lab1 "Low"
local lab2 "Some concerns"
local lab3 "High"
local lab4 "Very high"

local plots ""
local leg ""
local j = 0
forvalues r = 1/4 {
    quietly count if rob == `r'
    if r(N) > 0 {
        local ++j
        local plots `"`plots' (scatter order xpos if rob == `r', msymbol(O) msize(medlarge) mcolor(`col`r''))"'
        local leg `"`leg' `j' "`lab`r''""'
    }
}

twoway `plots',                                                           ///
    ylabel(1(1)`=_N', valuelabel angle(0) labsize(vsmall) nogrid)          ///
    xlabel(-1 `""Incumbent" "loses""' 0 `""No clear" "direction""' ///
        1 `""Incumbent" "gains""', labsize(small))                         ///
    xscale(range(-1.6 1.6)) ytitle("") xtitle("")                          ///
    legend(order(`leg') title("Risk of bias", size(small)) rows(1)         ///
        position(6) size(small))                                           ///
    title("Effect direction, SWiM samples (n = `=_N')", size(small)        ///
        position(11))                                                      ///
    note("One marker per independent sample (overlapping samples removed by the protocol rule)," ///
         "ordered by overall risk of bias (ROBINS-E), lowest at the top.", ///
        size(vsmall))                                                      ///
    graphregion(margin(l+8 r+3)) plotregion(margin(l+2 r+2)) xsize(8) ysize(10)
graph export "$out/fig6_effect_direction.png", replace width(2400)
graph export "$out/fig6_effect_direction.pdf", replace
