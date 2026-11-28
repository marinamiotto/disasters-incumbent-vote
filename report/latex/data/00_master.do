* =============================================================================
* Natural disasters and the incumbent vote: synthesis (stage 11)
* 00_master.do  -  runs the whole synthesis from the shared files
*
* Stata 18. Before running:
*   1. Clone the repository (folder G_synthesis holds this code and its data).
*   2. Write the path of that folder on your computer in the global "root" below.
*   3. In Stata: do "<path>/02_code/00_master.do"
*
* Inputs (01_data/raw, never edited by hand after they are frozen)
*   FINAL_DATASET_resolved.xlsx  stage 9 output (copy of the frozen file)
*   robins_e_final.csv           stage 10 output: study, rob_overall
*   overlap_groups.csv           studies of the same disaster, election and
*                                units (protocol: one estimate per
*                                independent sample)
* Outputs
*   01_data   analysis_meta.csv/.dta, analysis_swim.csv/.dta, analysis_all.dta
*   03_output synthesis_log.log, results_table.csv, overlap_decisions.csv,
*             swim_table.csv, figures (.png and .pdf)
* =============================================================================

version 18
clear all
set more off
set linesize 120

* ---- path to the SYNTHESIS (stage 11) folder on your computer --------------
global root "<path to the folder G_synthesis>"

global data "$root/01_data"
global code "$root/02_code"
global out  "$root/03_output"
capture mkdir "$out"

* All analytic choices are fixed in the code and documented where they are
* applied. They were decided before the first run and are not changed after
* seeing results; a bug fix that changes a number is logged in PROJECT_LOG.

capture log close
log using "$out/synthesis_log.log", text replace

display as text "Synthesis run started: `c(current_date)' `c(current_time)'"
display as text "Stata version: `c(stata_version)'"

do "$code/01_build_analysis_data.do"
do "$code/02_meta_analysis.do"
do "$code/03_swim.do"

display as text "Synthesis run finished: `c(current_date)' `c(current_time)'"
log close
