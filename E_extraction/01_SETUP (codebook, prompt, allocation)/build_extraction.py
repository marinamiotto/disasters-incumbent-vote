"""Stage 9 extraction pack: one extraction workbook per person for the 55 included studies.
Usage: python build_extraction.py <inc.pkl> <allocation.csv> <out dir>
Allocation: the coordinator divided the 55 studies among persons 1-5 at random (9-12 each); the result is
extraction_allocation.csv (Study ID, Person, order within person), read here as given.
"""
import sys, os
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter as L

INC, ALLOC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
inc = pd.read_pickle(INC)
inc = inc[inc.index != 'R0441']
main = inc[inc.Main].copy()
others = inc[~inc.Main].groupby('Unit').apply(lambda x: ', '.join(sorted(x.index)))
main['Linked'] = main.Unit.map(others)
main['StudyID'] = main.index          # the main report ID is the study ID used from now on
alloc = pd.read_csv(ALLOC, index_col='Study ID')
assert set(alloc.index) == set(main.index), 'allocation and included studies differ'
main['Person'] = alloc.Person.reindex(main.index).astype(int)
main['Order'] = alloc.Order.reindex(main.index).astype(int)   # order within each person's list

def yr(v):
    try: return str(int(float(v)))
    except (TypeError, ValueError): return None
def val(v): return None if v is None or (isinstance(v, float) and np.isnan(v)) else v

ARIAL = 'Arial'; bold = Font(name=ARIAL, bold=True); reg = Font(name=ARIAL)
head = PatternFill('solid', start_color='D9E1F2'); grey = PatternFill('solid', start_color='EDEDED')
yel = PatternFill('solid', start_color='FFF2CC'); calc = PatternFill('solid', start_color='E2EFDA')
wrap = Alignment(wrap_text=True, vertical='top')

# ---------------- fields: (header, width, kind, list or None, codebook definition)
# kind: g = prefilled grey, y = input, c = formula
F = [
 ('Study ID', 9, 'g', None, 'ID of the main report, used as the study ID from now on.'),
 ('Estimate no.', 7, 'y', None, '1 for the first estimate of the study; 2, 3, ... for further rows of the same study (copy the row and change the number).'),
 ('Linked report IDs', 16, 'g', None, 'Other included reports of the same study (versions). Used only for information missing from the main report.'),
 ('Authors', 22, 'g', None, 'As in the database record.'),
 ('Year', 6, 'g', None, 'Year of the main report.'),
 ('Title', 34, 'g', None, 'Title of the main report.'),
 ('Publication type', 13, 'y', 'journal article,working paper,thesis,book chapter,conference paper', 'Type of the main report.'),
 ('Peer-reviewed (0/1)', 9, 'y', '0,1', '1 if the main report is published in a peer-reviewed journal.'),
 ('Language of full text', 10, 'y', None, 'Language of the full text (e.g. English).'),
 ('Translated (0/1)', 9, 'y', '0,1', '1 if the full text was read in machine translation.'),
 ('Country', 12, 'y', None, 'Country (or countries) of the elections analysed.'),
 ('Incumbent office level', 11, 'y', 'local,regional,national', 'Level of the office held by the incumbent (mayor = local; governor or state = regional; president, prime minister, national government = national).'),
 ('Election level analysed', 11, 'y', 'local,regional,national,supranational', 'Level of the election whose results are the outcome.'),
 ('Election date (YYYY-MM)', 10, 'y', None, 'Date of the first election after the event that the estimate refers to; YYYY-MM, or YYYY if only the year is known; a range if the estimate pools several elections.'),
 ('Use in synthesis (Y/N)', 9, 'y', 'Y,N', 'Y for the estimate chosen by the extractor instructions (headline specification, first election after the event, main election level). N for other rows kept only for the exploratory description by level.'),
 ('Hazard family', 13, 'y', 'geophysical,meteorological,hydrological,climatological', 'Family of the hazard (protocol list).'),
 ('Hazard type', 13, 'y', 'earthquake,tsunami,volcanic eruption,tropical cyclone,tornado,other severe storm,flood,landslide,drought,wildfire,several', 'Type of the hazard; "several" if the estimate pools different types.'),
 ('Event date (YYYY-MM)', 10, 'y', None, 'Date of the disaster; YYYY-MM or YYYY; a range if several events are pooled.'),
 ('Months from event to election', 9, 'y', None, 'Number of months between the event and the election (whole number); for pooled events, the mean or range reported. Leave empty if it cannot be determined.'),
 ('Exposure measure', 10, 'y', 'binary,continuous', 'binary = affected vs unaffected units (dummy); continuous = rainfall, damage, intensity, distance, etc.'),
 ('Exposure definition and unit', 24, 'y', None, 'How the study defines exposure (e.g. "municipality flooded in June 2013 (dummy)", "damage per capita in USD 1,000").'),
 ('Wildfire cause', 12, 'y', 'accidental or natural,intentional,not reported,not applicable', 'Only for wildfires: cause if reported; otherwise "not applicable".'),
 ('Incumbent definition used by the study', 24, 'y', None, 'Who the study treats as the incumbent (e.g. "mayor\'s party", "CDU/CSU, party of the chancellor").'),
 ('Incumbent refers to', 14, 'y', 'party of head of executive,coalition total', 'Whether the estimate is for the party of the head of the executive or a coalition total (flagged).'),
 ('Method', 16, 'y', 'difference-in-differences or event study,panel fixed effects,change-on-change regression,synthetic control,regression discontinuity,instrumental variables,matching', 'Identification design of the chosen estimate.'),
 ('Data level', 13, 'y', 'aggregate official results,individual reported vote', 'Aggregate official results for electoral units, or individual reported vote in a real election.'),
 ('Units (n)', 8, 'y', None, 'Number of units (municipalities, counties, districts, individuals) in the chosen specification.'),
 ('Observations (n)', 9, 'y', None, 'Number of observations in the chosen specification (as reported).'),
 ('Post-event controls (0/1)', 9, 'y', '0,1', '1 if the chosen specification controls for post-event variables such as relief. The rules say never choose such a specification; 1 only if no other exists (explain in Notes).'),
 ('Estimate as reported', 10, 'y', None, 'Coefficient exactly as reported (number, with its sign).'),
 ('Metric', 13, 'y', 'percentage points,share 0-1,probability 0-1 (LPM),logit or probit,odds ratio,other', 'Metric of the reported estimate. percentage points = already on a 0-100 scale.'),
 ('SE reported', 9, 'y', None, 'Standard error as reported (same scale as the estimate).'),
 ('t or z statistic', 8, 'y', None, 'Only if no SE is reported.'),
 ('CI lower', 8, 'y', None, 'Only if neither SE nor t/z is reported.'),
 ('CI upper', 8, 'y', None, 'Only if neither SE nor t/z is reported.'),
 ('CI level', 7, 'y', '95,90', 'Level of the confidence interval (95 or 90).'),
 ('Exact p-value', 8, 'y', None, 'Only if neither SE, t/z nor CI is reported, and the p-value is exact (not "p<0.05").'),
 ('Stars only (0/1)', 8, 'y', '0,1', '1 if only significance stars are reported (no SE derivable): the estimate goes to SWiM.'),
 ('Direction', 12, 'y', 'incumbent gains,incumbent loses,no effect reported', 'Direction of the effect on the incumbent (after any sign reversal).'),
 ('Significance', 11, 'y', 'p<0.01,p<0.05,p<0.10,not significant', 'Statistical significance as reported.'),
 ('Table', 7, 'y', None, 'Table (or figure) of the chosen estimate.'),
 ('Column', 7, 'y', None, 'Column of the chosen estimate.'),
 ('Page', 6, 'y', None, 'Page of the PDF.'),
 ('Why this specification', 24, 'y', None, 'One sentence: why this estimate (e.g. "authors\' headline, Table 2 col. 3, no post-event controls").'),
 ('Sign reversed (0/1)', 8, 'y', '0,1', '1 only when the reported share is the exact complement of the incumbent\'s (two candidates, two-party share, or all other parties combined).'),
 ('Extractor (initials)', 8, 'y', None, 'Initials of the human extractor.'),
 ('Author contact needed (0/1)', 9, 'y', '0,1', '1 if the SE cannot be derived and the authors should be contacted.'),
 ('Notes', 26, 'y', None, 'Anything useful: coalition total, pooled events, values taken from a linked report (write its ID), doubts.'),
 # formulas
 ('SE used', 9, 'c', None, 'Formula: SE in the reported scale, in the protocol order (SE, then from t/z, then from the CI, then from the exact p-value).'),
 ('SE source', 10, 'c', None, 'Formula: which statistic gave the SE.'),
 ('Estimate (pp)', 9, 'c', None, 'Formula: estimate in percentage points (x100 for 0-1 scales; sign reversed if flagged). Empty for logit/probit, odds ratios and other metrics.'),
 ('SE (pp)', 8, 'c', None, 'Formula: standard error in percentage points.'),
 ('Goes to', 12, 'c', None, 'Formula: "meta-analysis" (binary exposure, convertible metric and SE) or "SWiM" (continuous exposure, no SE, or non-convertible metric).'),
 ('Sheet check', 26, 'c', None, 'Formula: OK, or what is missing.'),
]
H = [f[0] for f in F]
C = {h: L(i + 1) for i, h in enumerate(H)}

def formulas(r):
    g = lambda h: f'{C[h]}{r}'
    b, se, t, lo, up, lev, p = g('Estimate as reported'), g('SE reported'), g('t or z statistic'), g('CI lower'), g('CI upper'), g('CI level'), g('Exact p-value')
    z = f'IF({lev}=90,1.645,1.96)'
    seu = (f'=IF({b}="","",IF({se}<>"",{se},IF({t}<>"",ABS({b})/ABS({t}),IF(AND({lo}<>"",{up}<>""),({up}-{lo})/(2*{z}),'
           f'IF({p}<>"",ABS({b})/NORMSINV(1-{p}/2),"")))))')
    src = (f'=IF({b}="","",IF({se}<>"","reported SE",IF({t}<>"","t or z",IF(AND({lo}<>"",{up}<>""),"CI",IF({p}<>"","exact p","none")))))')
    met, rev, seuse = g('Metric'), g('Sign reversed (0/1)'), g('SE used')
    fac = f'IF({met}="percentage points",1,IF(OR({met}="share 0-1",{met}="probability 0-1 (LPM)"),100,0))'
    sgn = f'IF({rev}=1,-1,1)'
    est = f'=IF(OR({b}="",{fac}=0),"",{b}*{fac}*{sgn})'
    sepp = f'=IF(OR({seuse}="",{fac}=0),"",{seuse}*{fac})'
    expo, stars = g('Exposure measure'), g('Stars only (0/1)')
    goes = (f'=IF({g("Study ID")}="","",IF({expo}="","",IF(OR({expo}="continuous",{stars}=1,{g("Estimate (pp)")}="",{g("SE (pp)")}=""),"SWiM","meta-analysis")))')
    req_all = ['Estimate no.', 'Publication type', 'Peer-reviewed (0/1)', 'Country', 'Incumbent office level', 'Election level analysed',
               'Use in synthesis (Y/N)', 'Hazard family', 'Hazard type', 'Exposure measure', 'Method', 'Data level', 'Direction', 'Significance',
               'Table', 'Page', 'Why this specification', 'Extractor (initials)']
    req_bin = ['Estimate as reported', 'Metric', 'Incumbent refers to']
    miss_all = '+'.join(f'({g(h)}="")' for h in req_all)
    miss_bin = '+'.join(f'({g(h)}="")' for h in req_bin)
    chk = (f'=IF({g("Extractor (initials)")}&{g("Hazard type")}&{g("Method")}="","",IF({miss_all}>0,"Fill the required fields (see Read me)",'
           f'IF(AND({expo}="binary",{miss_bin}>0),"Binary exposure: add estimate, metric, incumbent",'
           f'IF(AND({expo}="binary",{g("Stars only (0/1)")}<>1,{g("SE used")}=""),"No SE derivable: Stars only = 1 or author contact",'
           f'IF(AND({g("Hazard type")}="wildfire",OR({g("Wildfire cause")}="",{g("Wildfire cause")}="not applicable")),"Wildfire: add the cause",'
           f'IF({g("Post-event controls (0/1)")}=1,"Post-event controls: explain in Notes","OK"))))))')
    return {'SE used': seu, 'SE source': src, 'Estimate (pp)': est, 'SE (pp)': sepp, 'Goes to': goes, 'Sheet check': chk}

README = [
 ('DATA EXTRACTION (stage 9): person {p}', None),
 ('Your name or initials', ''),
 ('What this is', 'Your {n} included studies. For each study you extract the fields of the sheet "Extraction" from the PDF. Each study is also extracted, separately, by the AI; the two extractions are compared field by field and a second author resolves every difference against the full text.'),
 ('Where the PDFs are', 'Drive > INCLUDED - 55 studies (main reports), file <Study ID>.pdf. The other versions of the same study (column "Linked report IDs") are in the PDF folder: use them only for a number missing from the main report, and write their ID in Notes.'),
 ('Rows', 'One row per estimate. Each study has one row ready. If you need more (another election level, separate events or countries with no pooled estimate), copy the row, paste it below, and change "Estimate no." to 2, 3, ...'),
 ('Which estimate', 'The authors\' headline or benchmark specification, controlling only for variables determined BEFORE the event; never a specification that controls for relief or other post-event variables. If the authors name no headline: main results table, full sample, main outcome definition, the specification with the most pre-event controls. For wildfires, prefer accidental or natural fires if reported. Write why in "Why this specification".'),
 ('Which election', 'The first election after the event. If several election levels are reported for the same units, the level the authors treat as their main analysis gets "Use in synthesis" = Y; other levels get N.'),
 ('Which incumbent', 'The party of the head of the executive; a coalition total only if that is all the study reports (choose "coalition total").'),
 ('Direction and sign', 'Positive = the incumbent gains. Reverse the sign (Sign reversed = 1) only when the reported share is the exact complement of the incumbent\'s: two candidates, the two-party share, or all other parties combined.'),
 ('Units', 'Write the estimate exactly as reported and choose its Metric. The sheet converts 0-1 shares and linear-probability coefficients to percentage points. Logit/probit and odds ratios are not converted: use them only if the study also reports a marginal effect with its SE (then extract the marginal effect).'),
 ('Standard error', 'Write the SE if reported. Otherwise the t/z statistic; otherwise the confidence interval (with its level); otherwise the exact p-value. The sheet computes the SE in that order. Stars only: Stars only = 1 (the study goes to SWiM). If no SE can be derived, Author contact needed = 1.'),
 ('Continuous exposure', 'If exposure is continuous (rainfall, damage, intensity...), fill identification, setting, exposure and design, plus Direction and Significance. The estimate and SE fields can stay empty: these studies are summarised by direction (SWiM), not pooled.'),
 ('Traceability', 'Always write Table, Column and Page of the number you take.'),
 ('Required fields', 'Estimate no., Publication type, Peer-reviewed, Country, office level, election level, Use in synthesis, Hazard family and type, Exposure measure, Method, Data level, Direction, Significance, Table, Page, Why this specification, Extractor. For binary exposure also: Estimate as reported, Metric, Incumbent refers to, and an SE source.'),
 ('Green columns', 'Formulas: SE used, SE source, Estimate (pp), SE (pp), Goes to, Sheet check. Do not type in them. Every row must read OK.'),
 ('Codebook', 'Tab "Codebook": the definition of every field.'),
 ('After you finish', '1. Save and upload your sheet. 2. Only then run the AI on each of your studies with the AI prompt (file AI_extraction_prompt.txt), in a NEW conversation each time, outside any Project, with memory, past-chat search, web search and connectors OFF, attaching only the PDF. 3. Save each AI answer, unedited, as <Study ID>_AI_extraction.txt. 4. Fill one row per run in the tab "AI runs". Do not change your sheet after seeing the AI output.'),
]

def person_book(p, rows):
    wb = Workbook(); ws0 = wb.active; ws0.title = 'Read me'
    for i, (x, y) in enumerate(README, 1):
        c = ws0.cell(i, 1, x.format(p=p, n=len(rows))); c.font = bold; c.alignment = wrap
        if y is not None:
            c2 = ws0.cell(i, 2, y.format(p=p, n=len(rows))); c2.font = reg; c2.alignment = wrap
            if x.startswith('Your name'): c2.fill = yel
    ws0['A1'].font = Font(name=ARIAL, bold=True, size=12)
    ws0.column_dimensions['A'].width = 22; ws0.column_dimensions['B'].width = 125
    # studies tab
    st = wb.create_sheet('Studies')
    sh = ['No.', 'Study ID (PDF name)', 'Linked report IDs', 'Year', 'Authors', 'Title', 'Journal / series', 'DOI']
    for j, h in enumerate(sh, 1):
        c = st.cell(1, j, h); c.font = bold; c.fill = head
    for i, (sid, r) in enumerate(rows.iterrows(), 2):
        for j, v in enumerate([i - 1, sid, val(r.Linked), yr(r.Year), r.Authors, r.Title, val(r['Journal / series']), val(r.DOI)], 1):
            c = st.cell(i, j, v); c.font = reg; c.alignment = wrap
    for j, w in enumerate([5, 12, 22, 6, 30, 60, 26, 26], 1): st.column_dimensions[L(j)].width = w
    st.freeze_panes = 'C2'
    # extraction tab
    ws = wb.create_sheet('Extraction')
    for j, (h, w, kind, lst, _) in enumerate(F, 1):
        c = ws.cell(1, j, h); c.font = bold; c.alignment = Alignment(wrap_text=True, vertical='center')
        c.fill = {'g': head, 'y': yel, 'c': calc}[kind]; ws.column_dimensions[L(j)].width = w
    ws.row_dimensions[1].height = 60
    NROW = len(rows) + 40      # spare rows for extra estimates
    for i in range(2, NROW + 2):
        fm = formulas(i)
        for j, (h, w, kind, lst, _) in enumerate(F, 1):
            c = ws.cell(i, j); c.font = reg
            if kind == 'c': c.value = fm[h]; c.fill = calc
            elif kind == 'y': c.fill = yel
    for i, (sid, r) in enumerate(rows.iterrows(), 2):
        pre = {'Study ID': sid, 'Estimate no.': 1, 'Linked report IDs': val(r.Linked), 'Authors': r.Authors, 'Year': yr(r.Year), 'Title': r.Title}
        for h, v in pre.items():
            c = ws[f'{C[h]}{i}']; c.value = v
            if F[H.index(h)][2] == 'g': c.fill = grey
    last = NROW + 1
    for h, w, kind, lst, _ in F:
        if lst:
            dv = DataValidation(type='list', formula1=f'"{lst}"', allow_blank=True); dv.add(f'{C[h]}2:{C[h]}{last}'); ws.add_data_validation(dv)
    for h in ['SE used', 'Estimate (pp)', 'SE (pp)']:
        for i in range(2, last + 1): ws[f'{C[h]}{i}'].number_format = '0.000'
    ws.freeze_panes = 'C2'
    # codebook
    cb = wb.create_sheet('Codebook')
    for j, h in enumerate(['Field', 'Group', 'Allowed values', 'Definition'], 1):
        c = cb.cell(1, j, h); c.font = bold; c.fill = head
    groups = ['Identification'] * 10 + ['Setting'] * 5 + ['Exposure'] * 7 + ['Incumbent'] * 2 + ['Design'] * 5 + ['Result'] * 15 + ['Converted result'] * 1 + ['Process'] * 3 + ['Converted result (formula)'] * 6
    for i, (f, g) in enumerate(zip(F, groups), 2):
        for j, v in enumerate([f[0], g, f[3] or ('formula' if f[2] == 'c' else 'free text / number'), f[4]], 1):
            c = cb.cell(i, j, v); c.font = reg; c.alignment = wrap
    for j, w in enumerate([28, 22, 40, 90], 1): cb.column_dimensions[L(j)].width = w
    # AI runs
    ar = wb.create_sheet('AI runs')
    ah = ['Study ID', 'Date', 'Model', 'Interface', 'Outside any Project (Y/N)', 'Memory and past-chat search off (Y/N)', 'Web search and connectors off (Y/N)', 'New conversation (Y/N)', 'Input file', 'Output file', 'Notes (problems, re-runs)']
    for j, h in enumerate(ah, 1):
        c = ar.cell(1, j, h); c.font = bold; c.fill = head; c.alignment = Alignment(wrap_text=True); ar.column_dimensions[L(j)].width = 14 if j > 1 else 10
    for i, sid in enumerate(rows.index, 2):
        vals = [sid, None, 'Claude Opus 5.5', 'claude.ai', None, None, None, None, f'{sid}.pdf', f'{sid}_AI_extraction.txt', None]
        for j, v in enumerate(vals, 1):
            c = ar.cell(i, j, v); c.font = reg
            if j not in (1, 3, 4, 9, 10): c.fill = yel
    dv = DataValidation(type='list', formula1='"Y,N"', allow_blank=True); dv.add(f'E2:H{len(rows) + 1}'); ar.add_data_validation(dv)
    wb.save(os.path.join(OUT, f'EXTRACTION_person_{p}.xlsx'))

for p in range(1, 6):
    rows = main[main.Person == p].sort_values('Order')
    person_book(p, rows)

# allocation + codebook csv
main[['Person', 'Order', 'Linked', 'Year', 'Authors', 'Title']].rename(columns={'Linked': 'Linked report IDs'}).rename_axis('Study ID').sort_values(['Person', 'Order']).to_csv(os.path.join(OUT, 'extraction_allocation.csv'))
pd.DataFrame([(f[0], f[3] or ('formula' if f[2] == 'c' else 'free text / number'), f[4]) for f in F], columns=['Field', 'Allowed values', 'Definition']).to_csv(os.path.join(OUT, 'extraction_codebook.csv'), index=False)
print(main.Person.value_counts().sort_index().to_dict())
print(','.join(H))
