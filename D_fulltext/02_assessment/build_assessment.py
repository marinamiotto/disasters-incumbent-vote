"""Stage 8 full-text assessment: allocation of retrieved records to pairs of readers
and one assessment workbook per person.

Usage: python build_assessment.py <merged coordinator xlsx> <out dir>

Allocation (protocol, stage 8): two authors assess each retrieved record independently.
Versions of the same study (group column) form one unit and go to the same pair.
Units are put in a random reading order (partial-review contingency) and dealt
to pairs so that the five workloads are balanced. Seed: numpy.random.default_rng(202611242).
"""
import sys, os, itertools
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = 202611242
os.makedirs(OUT, exist_ok=True)

a = pd.read_excel(SRC, 'All records')
r = a[a['STATUS'] == 'Retrieved'].copy().reset_index(drop=True)
grp = r['Same study (group)']
r['Unit'] = np.where(grp.notna(), grp, r['ID'])
members = r.groupby('Unit')['ID'].apply(lambda s: sorted(s)).to_dict()
units = sorted(members)

rng = np.random.default_rng(SEED)
order = list(rng.permutation(units))                     # global random reading order
rank = {u: k for k, u in enumerate(order)}

if len(sys.argv) > 3:
    # keep an existing allocation (KEY csv): same pairs, readers and order; records no longer retrieved drop out
    key = pd.read_csv(sys.argv[3]).set_index('ID')
    assert set(r['ID']) <= set(key.index), 'record not in the existing allocation'
    r['Order (unit)'] = r['ID'].map(key['Order (unit)'])
    r['Reader 1'] = r['ID'].map(key['Reader 1']); r['Reader 2'] = r['ID'].map(key['Reader 2'])
    people = [1, 2, 3, 4, 5]; pairs = list(itertools.combinations(people, 2))
    load = {p: int(((r['Reader 1'] == p) | (r['Reader 2'] == p)).sum()) for p in people}
    r1 = {p: int((r['Reader 1'] == p).sum()) for p in people}; pairuse = {}
else:
    # deal units to pairs: largest units first, then lowest combined load, then least-used pair
    people = [1, 2, 3, 4, 5]
    pairs = list(itertools.combinations(people, 2))
    load = {p: 0 for p in people}; r1 = {p: 0 for p in people}; pairuse = {pr: 0 for pr in pairs}
    deal = sorted(order, key=lambda u: -len(members[u]))     # stable: ties keep the random order
    alloc = {}
    for u in deal:
        n = len(members[u])
        tie = rng.random(len(pairs))
        best = min(range(len(pairs)), key=lambda k: (load[pairs[k][0]] + load[pairs[k][1]],
                                                     max(load[pairs[k][0]], load[pairs[k][1]]),
                                                     pairuse[pairs[k]], tie[k]))
        pa, pb = pairs[best]
        first = pa if (r1[pa], rng.random()) < (r1[pb], rng.random()) else pb
        second = pb if first == pa else pa
        alloc[u] = (first, second)
        load[pa] += n; load[pb] += n; r1[first] += n; pairuse[(pa, pb)] += 1

    r['Order (unit)'] = r['Unit'].map(rank) + 1
    r['Reader 1'] = r['Unit'].map(lambda u: alloc[u][0])
    r['Reader 2'] = r['Unit'].map(lambda u: alloc[u][1])
r = r.sort_values(['Order (unit)', 'ID']).reset_index(drop=True)
r['Same study'] = r['Unit'].map(lambda u: '' if not str(u).startswith('S') or len(members[u]) < 2
                                else f"{u}: " + ', '.join(members[u]))

def lang(row):
    L = str(row['LANGUAGE OF THE FULL TEXT'])
    if L.startswith('Other'):
        n = str(row['Notes (what you tried, if not found)'])
        return n.split('.')[0].strip() if n != 'nan' else 'Other'
    return L
r['Language'] = r.apply(lang, axis=1)

def yr(v):
    try: return str(int(float(v)))
    except (TypeError, ValueError): return None if v is None or (isinstance(v,float) and np.isnan(v)) else str(v)

ARIAL = 'Arial'
bold = Font(name=ARIAL, bold=True); reg = Font(name=ARIAL)
grey = PatternFill('solid', start_color='EDEDED'); yellow = PatternFill('solid', start_color='FFF2CC')
head = PatternFill('solid', start_color='D9E1F2')
wrap = Alignment(wrap_text=True, vertical='top')
thin = Border(bottom=Side(style='thin', color='BFBFBF'))

CRITERIA = [
 ("A study is included if it meets all four criteria:", ""),
 ("1", "Quantitative empirical study that reports at least one estimate of the effect of a natural-hazard exposure on the incumbent's vote share."),
 ("2", "Exposure: a real natural-hazard event of an eligible type, during the incumbent's term and before the election analysed."),
 ("3", "Outcome: the incumbent's vote share in a real election. Official results and individuals' reported vote in that election both qualify."),
 ("4", "Comparison: affected units are compared with unaffected or less-affected units (their own values before the event can be used as well, but not on their own), using one of the designs listed under Primary research question(s)."),
 ("Eligible designs", "Quantitative studies with a credible comparison: difference-in-differences and event studies, panel models with unit fixed effects, regressions of the change in vote share between elections, synthetic control, regression discontinuity (including geographic), matching or regression on the pre-disaster vote, and instrumental variables."),
 ("Eligible hazards", "Geophysical: earthquake, including a tsunami it triggers; volcanic eruption. Meteorological: tropical cyclone (hurricane, typhoon), tornado, other severe storm. Hydrological: flood, including flooding caused by extreme rainfall; landslide. Climatological: drought, including severe rainfall deficits; wildfire."),
 ("Hazards not eligible", "metaphorical uses of disaster terms (for example “political earthquake”); weather on election day, which concerns turnout rather than accountability; ordinary weather variation that the study does not treat as extreme; extreme-temperature events (heatwaves, cold waves); epidemics and pandemics; man-made and technological disasters, and earthquakes induced by human activity; wars and other conflicts; animal attacks (for example shark attacks); the government's response on its own: studies whose only exposure is relief payments, aid or disaster declarations. Studies that report both an estimate for the disaster and one for the response are included for the disaster estimate only. A study that uses disaster declarations only to identify the affected areas is eligible; its exposure measure is assessed in risk of bias."),
 ("Outcome", "Incumbent vote share, in percentage points. Vote share is the share of valid votes (or of votes cast, if the study does not separate the two); a share of registered voters is not eligible, because it also moves with turnout. It is measured from official results for electoral units or, in individual-level studies, as the probability of having voted for the incumbent in a real election."),
 ("Who counts as the incumbent", "The party or candidate holding the office at stake when the disaster occurred. In coalitions, the party of the head of the executive (mayor, governor, president, prime minister). If a study reports only the coalition total, that total is used and flagged. When the election analysed is for a different level than the incumbent's office (for example, European Parliament elections used to measure support for a regional or national governing party), the estimate is eligible, and both the office level and the election level are recorded."),
 ("A study is excluded if any of these applies:", ""),
 ("", "Not quantitative: theory, commentary, simulations, qualitative or purely descriptive work; reviews and meta-analyses (used only as sources for citation searching)."),
 ("", "Exposure not eligible: any of the cases listed as not eligible under Independent variable(s), including studies whose only exposure is the government's response."),
 ("", "Outcome not eligible: no incumbent vote share, for example re-election or winning only; a share of registered voters; turnout only; approval, trust, polls or voting intention; hypothetical vote choice (survey or conjoint experiments with hypothetical candidates); referendums; votes for non-incumbent parties only (for example green parties); aid allocation; policy outcomes."),
 ("", "No eligible comparison: a single cross-sectional regression of vote on exposure with no pre-disaster baseline (no lagged outcome, no unit fixed effects, no earlier election) and no discontinuity or instrumental-variable design; a before-and-after comparison of affected units with no unaffected or less-affected comparison group."),
 ("", "Retracted publications."),
 ("Not reasons to exclude:", ""),
 ("", "No standard error, or a continuous exposure: the study is included and summarised by the direction of its effect (SWiM)."),
 ("", "Several reports of the same study, several studies of the same disaster and election, or reanalyses of the same data: reports are linked, and one estimate per independent sample enters the meta-analysis (see Extractor instructions)."),
 ("", "A language other than English."),
 ("Codes at full text (the first that fails is recorded)", ""),
 ("F1", "Not a quantitative empirical study with an estimate of the disaster's effect on an electoral outcome"),
 ("F2", "Exposure not eligible: type, not a real event, not during the incumbent's term before the election, or the government's response only"),
 ("F3", "Outcome not eligible: no incumbent vote share in a real election (for example re-election only, or a share of registered voters)"),
 ("F4", "No eligible comparison"),
 ("F5", "Retracted"),
]

def criteria_sheet(wb):
    ws = wb.create_sheet('Criteria (protocol)')
    ws['A1'] = 'Full-text criteria, copied from the protocol (PROTOCOLLO DEFINITIVO). Do not edit.'; ws['A1'].font = bold
    for k, (x, y) in enumerate(CRITERIA, start=3):
        ws.cell(k, 1, x).font = bold if (y == '' or x.startswith('F') or x.isdigit() or x[:1].isupper()) else reg
        ws.cell(k, 2, y).font = reg
        ws.cell(k, 1).alignment = wrap; ws.cell(k, 2).alignment = wrap
    ws.column_dimensions['A'].width = 30; ws.column_dimensions['B'].width = 120
    return ws

README = [
 ("FULL-TEXT ASSESSMENT (stage 8): person {p}", None),
 ("Your name or initials", ""),
 ("What this is", "Your {n} records for the full-text assessment. Each record is read by two authors independently; a third author resolves disagreements (protocol, stage 8). You do not know who the other reader is: do not discuss records until both of you have handed in."),
 ("Where the PDFs are", "Drive > FULL TEXTS (stage 8) > PDF, file <ID>.pdf (for example R0139.pdf). Appendices are saved as <ID>_appendix.pdf."),
 ("Order", "Work from top to bottom, in the order of column \"Order\". The order is random: if time runs out, the records already assessed are a random sample (protocol, partial-review contingency)."),
 ("Step 1", "Read the full text: abstract, data, method and the main results tables. You do not need to read every page; stop as soon as one question is clearly N."),
 ("Step 2", "Answer Q1 to Q4 with Y, N or ?, and Retracted with Y or N. The questions follow the four inclusion criteria in the sheet \"Criteria (protocol)\"."),
 ("Step 3 - DECISION", "Include only if Q1-Q4 are all Y and the paper is not retracted. Exclude if a question is N: CODE = the first N in order (Q1 -> F1, Q2 -> F2, Q3 -> F3, Q4 -> F4; retracted -> F5)."),
 ("Step 4 - UNSURE", "If a question is still ? after reading, choose the decision you think more likely and write Y in UNSURE. The record then goes to the third author even if the two readers agree."),
 ("Step 5 - WHERE", "Write where the decision comes from: page, section or table, with a few words (for example \"p. 9, Table 2: DV = re-election\"). Required for every Exclude and every Include."),
 ("Step 6 - TAG", "review = a review or meta-analysis on the topic (exclude it F1: its reference list is used for citation searching); version = another version of a study (write the other ID in Notes); reanalysis = reanalysis of another study's data; otherwise none."),
 ("Same study", "Records with the same group (S01, S02, ...) are versions of the same study. You have all of them, one after the other. Assess each record on its own text, but consistently."),
 ("Non-English full texts", "Use machine translation (DeepL or Google Translate) to read them, and write \"translated\" in Notes."),
 ("Do not", "Do not use AI chat tools to decide; final eligibility decisions are made by humans (protocol). Do not change a decision after recording it. Do not change the grey columns. Do not open other people's sheets."),
 ("Frequent cases", "\"Political earthquake\", \"perfect storm\" and similar -> Q2 = N (F2). Shark attacks, heatwaves, pandemics -> F2. Only re-election or winning, only turnout, share of registered voters, votes for green parties only -> Q3 = N (F3). Editorials, news, book reviews, theory, qualitative case studies -> Q1 = N (F1). One cross-section with no baseline, or before-after with no comparison group -> Q4 = N (F4). No standard error or a continuous exposure is NOT a reason to exclude."),
 ("Sheet check", "The last column checks each row and says OK or what is missing."),
 ("Example row (format only)", "R0000 | Q1 Y | Q2 Y | Q3 N | Q4 ? | Retracted N | DECISION Exclude | CODE F3 | WHERE p. 9, Table 2: outcome is re-election only | TAG none | UNSURE (empty)"),
]

COLS = [('Order', 7, 'g'), ('ID', 8, 'g'), ('Same study', 20, 'g'), ('Type', 12, 'g'), ('Year', 6, 'g'),
        ('Authors', 24, 'g'), ('Title', 48, 'g'), ('Journal / series', 22, 'g'), ('DOI', 18, 'g'),
        ('PDF file', 11, 'g'), ('Language of full text', 11, 'g'), ('Version saved', 14, 'g'),
        ('Q1 Quantitative, with an estimate of the disaster\'s effect on an electoral outcome? (F1)', 14, 'y'),
        ('Q2 Real eligible natural hazard, during the incumbent\'s term, before the election (not the response only)? (F2)', 14, 'y'),
        ('Q3 Outcome = incumbent\'s vote share in a real election? (F3)', 14, 'y'),
        ('Q4 Affected vs unaffected or less-affected units, with an eligible design? (F4)', 14, 'y'),
        ('Retracted? (F5)', 10, 'y'), ('DECISION', 11, 'y'), ('CODE', 8, 'y'),
        ('WHERE (page / section / table)', 30, 'y'), ('TAG', 11, 'y'), ('UNSURE (Y = send to third author)', 12, 'y'),
        ('Notes', 30, 'y'), ('Sheet check', 34, 'c')]

def check_formula(i):
    N, O, P, Q, R, S, T, U = [f'{c}{i}' for c in 'MNOPQRST']  # Q1..Q4, Retracted, DECISION, CODE, WHERE
    exp = f'IF({N}="N","F1",IF({O}="N","F2",IF({P}="N","F3",IF({Q}="N","F4",IF({R}="Y","F5","")))))'
    return (f'=IF({S}="","",IF(OR({N}="",{O}="",{P}="",{Q}="",{R}=""),"Answer Q1-Q4 and Retracted",'
            f'IF(AND({S}="Include",OR({N}<>"Y",{O}<>"Y",{P}<>"Y",{Q}<>"Y",{R}="Y")),"Include needs Y on Q1-Q4 and not retracted",'
            f'IF(AND({S}="Include",{T}<>""),"Remove CODE (Include)",'
            f'IF(AND({S}="Exclude",{exp}=""),"Exclude needs an N (or Retracted = Y)",'
            f'IF(AND({S}="Exclude",{T}<>{exp}),"CODE should be "&{exp},'
            f'IF({U}="","Add WHERE","OK")))))))')

def person_book(p, rows):
    wb = Workbook(); ws0 = wb.active; ws0.title = 'Read me'
    for k, (x, y) in enumerate(README, start=1):
        c = ws0.cell(k, 1, x.format(p=p, n=len(rows))); c.font = bold if k == 1 or y is not None else bold; c.alignment = wrap
        if y is not None:
            c2 = ws0.cell(k, 2, y.format(p=p, n=len(rows))); c2.font = reg; c2.alignment = wrap
            if x == 'Your name or initials': c2.fill = yellow
    ws0['A1'].font = Font(name=ARIAL, bold=True, size=12)
    ws0.column_dimensions['A'].width = 28; ws0.column_dimensions['B'].width = 120
    ws = wb.create_sheet('Records')
    for j, (h, w, kind) in enumerate(COLS, start=1):
        c = ws.cell(1, j, h); c.font = bold; c.alignment = Alignment(wrap_text=True, vertical='center')
        c.fill = yellow if kind == 'y' else head
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.row_dimensions[1].height = 96
    for i, (_, x) in enumerate(rows.iterrows(), start=2):
        vals = [i - 1, x['ID'], x['Same study'], x['Type'],
                yr(x['Year']), x['Authors'], x['Title'],
                None if pd.isna(x['Journal / series']) else x['Journal / series'],
                None if pd.isna(x['DOI']) else x['DOI'], f"{x['ID']}.pdf", x['Language'], x['VERSION SAVED']]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(i, j, None if (isinstance(v, float) and np.isnan(v)) else v)
            c.font = reg; c.fill = grey; c.alignment = wrap
        for j in range(13, 24):
            ws.cell(i, j).fill = yellow; ws.cell(i, j).font = reg; ws.cell(i, j).alignment = wrap
        c = ws.cell(i, 24, check_formula(i)); c.font = reg
    last = len(rows) + 1
    def dv(cells, lst):
        d = DataValidation(type='list', formula1=f'"{lst}"', allow_blank=True); d.add(cells); ws.add_data_validation(d)
    dv(f'M2:P{last}', 'Y,N,?'); dv(f'Q2:Q{last}', 'Y,N'); dv(f'R2:R{last}', 'Include,Exclude')
    dv(f'S2:S{last}', 'F1,F2,F3,F4,F5'); dv(f'U2:U{last}', 'none,review,version,reanalysis'); dv(f'V2:V{last}', 'Y')
    ws.freeze_panes = 'C2'; ws.auto_filter.ref = f'A1:X{last}'
    criteria_sheet(wb)
    wb.save(os.path.join(OUT, f'FULLTEXT_assessment_person_{p}.xlsx'))

for p in people:
    mine = r[(r['Reader 1'] == p) | (r['Reader 2'] == p)].copy()
    person_book(p, mine)

# coordinator allocation file
wb = Workbook(); ws = wb.active; ws.title = 'Read me'
info = [
 ('FULL-TEXT ASSESSMENT: allocation (coordinator only)', ''),
 ('Records', f'{len(r)} retrieved records ({r["Unit"].nunique()} units: versions of the same study form one unit and go to the same pair). The {308 - len(r)} records not retrieved are not assessed.'),
 ('Procedure', 'Protocol, stage 8: two authors assess each record independently against the four inclusion criteria and record the first criterion that fails (F1-F5). A third author resolves disagreements and records marked UNSURE. Agreement: Cohen\'s kappa (include vs exclude).'),
 ('Allocation', f'Units shuffled with numpy.random.default_rng({SEED}) to give a random reading order (partial-review contingency). Units were then dealt, largest first, to the pair of authors with the lowest combined load (ties: the least-used pair, then random). Within a pair, Reader 1 is the author with fewer Reader-1 records so far.'),
 ('If the second reader becomes the AI', 'Only if the TA approves it and the protocol is amended: humans keep the Reader 1 rows, and the AI reads the Reader 2 rows.'),
 ('Script', 'build_assessment.py (input: FULLTEXT_retrieval_COORDINATOR_merged.xlsx). Update 24/11: R0043 and R0442 turned out not retrievable and were removed; all other allocations and the order are unchanged (rebuilt from the first KEY).'),
]
for k, (x, y) in enumerate(info, start=1):
    ws.cell(k, 1, x).font = bold; ws.cell(k, 2, y).font = reg; ws.cell(k, 2).alignment = wrap
ws.column_dimensions['A'].width = 34; ws.column_dimensions['B'].width = 120
w2 = wb.create_sheet('Allocation')
cols = ['Order (unit)', 'ID', 'Same study', 'Reader 1', 'Reader 2', 'Type', 'Year', 'Authors', 'Title', 'Language', 'VERSION SAVED', 'Person']
names = ['Order (unit)', 'ID', 'Same study', 'Reader 1', 'Reader 2', 'Type', 'Year', 'Authors', 'Title', 'Language of full text', 'Version saved', 'Retrieved by']
for j, h in enumerate(names, start=1):
    c = w2.cell(1, j, h); c.font = bold; c.fill = head
for i, (_, x) in enumerate(r[cols].iterrows(), start=2):
    for j, v in enumerate(x.tolist(), start=1):
        if isinstance(v, float) and np.isnan(v): v = None
        if j == 7 and v is not None: v = yr(v)
        w2.cell(i, j, v).font = reg
for j, wd in enumerate([10, 8, 30, 9, 9, 13, 6, 26, 60, 12, 16, 10], start=1):
    w2.column_dimensions[get_column_letter(j)].width = wd
w2.freeze_panes = 'C2'
w3 = wb.create_sheet('Workload')
hd = ['Person', 'Records (total)', 'As Reader 1', 'As Reader 2']
for j, h in enumerate(hd, start=1):
    c = w3.cell(1, j, h); c.font = bold; c.fill = head
lastA = len(r) + 1
for k, p in enumerate(people, start=2):
    w3.cell(k, 1, p)
    w3.cell(k, 3, f"=COUNTIF(Allocation!$D$2:$D${lastA},A{k})")
    w3.cell(k, 4, f"=COUNTIF(Allocation!$E$2:$E${lastA},A{k})")
    w3.cell(k, 2, f"=C{k}+D{k}")
w3.cell(7, 1, 'All').font = bold
for j in 'BCD':
    w3[f'{j}7'] = f'=SUM({j}2:{j}6)'
w3['A9'] = 'Pairs (records read together)'; w3['A9'].font = bold
for k, (pa, pb) in enumerate(pairs, start=10):
    w3.cell(k, 1, f'{pa} & {pb}')
    w3.cell(k, 2, f'=COUNTIFS(Allocation!$D$2:$D${lastA},{pa},Allocation!$E$2:$E${lastA},{pb})+COUNTIFS(Allocation!$D$2:$D${lastA},{pb},Allocation!$E$2:$E${lastA},{pa})')
w3.column_dimensions['A'].width = 30
for col in 'BCD': w3.column_dimensions[col].width = 16
wb.save(os.path.join(OUT, 'FULLTEXT_assessment_ALLOCATION_coordinator_only.xlsx'))
r[['Order (unit)', 'ID', 'Unit', 'Reader 1', 'Reader 2']].to_csv(os.path.join(OUT, 'fulltext_assessment_allocation_KEY.csv'), index=False)
print('records', len(r), 'units', r['Unit'].nunique())
print('load', load, 'reader1', r1)
print('pairs', pairuse)
