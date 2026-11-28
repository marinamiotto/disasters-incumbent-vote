"""Stage 8 results: compare the two readings of every retrieved record, compute agreement,
and build third-author (adjudication) sheets plus a coordinator results workbook.
Usage: python build_adjudication.py <in dir with p1..p5.xlsx> <allocation KEY csv> <dir with blank assessment sheets> <out dir>
Third authors: never one of the two readers; versions of the same study go to the same third author;
balanced load; ties broken with numpy.random.default_rng(202611243).
"""
import sys, os, glob
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
sys.path.insert(0, os.path.dirname(__file__))
from load import load, check

IN, KEY, BLANK, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)
SEED = 202611243
d = load(IN); d['chk'] = d.apply(check, axis=1)
key = pd.read_csv(KEY)
meta = pd.concat([pd.read_excel(f, 'Records') for f in glob.glob(os.path.join(BLANK, 'FULLTEXT_assessment_person_*.xlsx'))]).drop_duplicates('ID').set_index('ID')
a = d.set_index(['ID', 'Person'])
F = ['Q1', 'Q2', 'Q3', 'Q4', 'RETR', 'DECISION', 'CODE', 'WHERE', 'TAG', 'UNSURE', 'NOTES', 'chk']
rows = []
for _, k in key.sort_values(['Order (unit)', 'ID']).iterrows():
    x = a.loc[(k.ID, k['Reader 1'])]; y = a.loc[(k.ID, k['Reader 2'])]
    r = {'Order': int(k['Order (unit)']), 'ID': k.ID, 'A': int(k['Reader 1']), 'B': int(k['Reader 2'])}
    for f in F: r[f + '_A'] = x[f]; r[f + '_B'] = y[f]
    rows.append(r)
c = pd.DataFrame(rows)
both = c.DECISION_A.notna() & c.DECISION_B.notna()
c['Status'] = np.where(~both, 'Missing decision', np.where(c.DECISION_A == c.DECISION_B, 'Agree', 'Disagree'))
reasons = []
for _, r in c.iterrows():
    w = []
    if r.Status == 'Disagree': w.append('disagreement')
    if r.Status == 'Missing decision': w.append('a reader gave no decision')
    if 'Y' in (r.UNSURE_A, r.UNSURE_B): w.append('UNSURE')
    if r.Status == 'Agree' and r.DECISION_A == 'Exclude' and pd.notna(r.CODE_A) and pd.notna(r.CODE_B) and r.CODE_A != r.CODE_B:
        w.append('both Exclude, different codes: choose the code')
    if (r.chk_A not in ('OK', 'No decision')) or (r.chk_B not in ('OK', 'No decision')): w.append('row not valid (' + '; '.join(v for v in (r.chk_A, r.chk_B) if v not in ('OK', 'No decision')) + ')')
    reasons.append(', '.join(w))
c['Why third author'] = reasons
c['To third'] = c['Why third author'] != ''
c['Group'] = c.ID.map(meta['Same study'])
for col in ['Title', 'Authors', 'Year', 'Journal / series', 'DOI', 'Type']:
    c[col] = c.ID.map(meta[col])

# third authors
t = c[c['To third']].copy()
t['Unit'] = t.Group.fillna(t.ID).map(lambda g: str(g).split(':')[0])
rng = np.random.default_rng(SEED)
units = list(dict.fromkeys(t.sort_values('Order').Unit))
units = sorted(units, key=lambda u: -(t.Unit == u).sum())
load_ = {p: 0 for p in range(1, 6)}; third = {}
for u in units:
    x = t[t.Unit == u]; readers = set(x.A) | set(x.B)
    cand = [p for p in range(1, 6) if p not in readers]
    tie = rng.random(len(cand))
    p = min(range(len(cand)), key=lambda i: (load_[cand[i]], tie[i]))
    third[u] = cand[p]; load_[cand[p]] += len(x)
t['Third'] = t.Unit.map(third)
c['Third author'] = c.ID.map(t.set_index('ID')['Third'])

bold = Font(name='Arial', bold=True); reg = Font(name='Arial')
head = PatternFill('solid', start_color='D9E1F2'); grey = PatternFill('solid', start_color='EDEDED'); yel = PatternFill('solid', start_color='FFF2CC')
wrap = Alignment(wrap_text=True, vertical='top')
def yr(v):
    try: return str(int(float(v)))
    except (TypeError, ValueError): return None
def val(v):
    if v is None or (isinstance(v, float) and np.isnan(v)): return None
    return v

# ---------- adjudicator sheets
RM = [
 ('THIRD AUTHOR (ADJUDICATION), full-text stage: person {p}', None),
 ('Your name or initials', ''),
 ('What this is', 'The {n} records in your sheet are records where the two readers disagreed, where one reader gave no decision, where a reader marked UNSURE, or where both excluded with different codes. You read the full text and take the final decision. You were not one of the two readers of any of them.'),
 ('What you see', 'Grey columns: the record, why it is here, and both readers\' answers (Q1-Q4, decision, code, where, notes). Reader notes often point to the page that matters, or to a problem with the PDF.'),
 ('Where the PDFs are', 'Drive > FULL TEXTS (stage 8) > PDF, file <ID>.pdf. If a reader says the PDF is wrong or incomplete, use the link or source in their notes when there is one.'),
 ('What you fill in', 'FINAL DECISION: Include, Exclude, or Not retrieved (only if the correct and complete full text cannot be obtained). CODE: for Exclude, the first criterion that fails (F1-F5), exactly as in the reader sheets. WHERE: page, section or table. REASON: one or two sentences (the protocol logs date, adjudicator, decision and reason). DATE.'),
 ('Criteria', 'Exactly the criteria of the full-text sheets (tab "Criteria (protocol)"). Include = Y on Q1-Q4 and not retracted. Exclude = the first criterion that clearly fails. No standard error, a continuous exposure or a non-English text are not reasons to exclude.'),
 ('Different codes', 'If the reason is "both Exclude, different codes", both readers excluded the record: confirm Exclude and choose the code of the first criterion that fails.'),
 ('Same study', 'Versions of the same study (S01, S02, ...) that need a decision are all in your sheet. Decide each on its own text, consistently.'),
 ('Sheet check', 'The last column says OK or what is missing.'),
]
CRIT = None
try:
    from openpyxl import load_workbook
    CRIT = load_workbook(glob.glob(os.path.join(BLANK, 'FULLTEXT_assessment_person_1.xlsx'))[0])['Criteria (protocol)']
except Exception:
    pass
ACOLS = [('No.', 6, 'g'), ('ID', 8, 'g'), ('Same study', 18, 'g'), ('Why it is here', 24, 'g'), ('Year', 6, 'g'), ('Authors', 22, 'g'), ('Title', 44, 'g'), ('Journal / series', 18, 'g'), ('DOI', 16, 'g'), ('PDF file', 10, 'g'),
         ('Reader A (person)', 8, 'g'), ('A: Q1 Q2 Q3 Q4 Retr', 12, 'g'), ('A: decision', 10, 'g'), ('A: code', 7, 'g'), ('A: where', 24, 'g'), ('A: notes', 34, 'g'),
         ('Reader B (person)', 8, 'g'), ('B: Q1 Q2 Q3 Q4 Retr', 12, 'g'), ('B: decision', 10, 'g'), ('B: code', 7, 'g'), ('B: where', 24, 'g'), ('B: notes', 34, 'g'),
         ('FINAL DECISION', 12, 'y'), ('CODE', 8, 'y'), ('WHERE (page / section / table)', 26, 'y'), ('REASON', 40, 'y'), ('DATE', 11, 'y'), ('Sheet check', 26, 'c')]
def qs(r, s):
    return ' '.join('-' if pd.isna(r[f'{q}_{s}']) else str(r[f'{q}_{s}']) for q in ['Q1', 'Q2', 'Q3', 'Q4', 'RETR'])
for p in range(1, 6):
    mine = t[t.Third == p].sort_values('Order')
    wb = Workbook(); ws0 = wb.active; ws0.title = 'Read me'
    for i, (x, y) in enumerate(RM, start=1):
        ws0.cell(i, 1, x.format(p=p, n=len(mine))).font = bold; ws0.cell(i, 1).alignment = wrap
        if y is not None:
            c2 = ws0.cell(i, 2, y.format(p=p, n=len(mine))); c2.font = reg; c2.alignment = wrap
            if x.startswith('Your name'): c2.fill = yel
    ws0['A1'].font = Font(name='Arial', bold=True, size=12)
    ws0.column_dimensions['A'].width = 26; ws0.column_dimensions['B'].width = 120
    ws = wb.create_sheet('Records')
    for j, (h, w, kind) in enumerate(ACOLS, start=1):
        cc = ws.cell(1, j, h); cc.font = bold; cc.alignment = Alignment(wrap_text=True, vertical='center')
        cc.fill = yel if kind == 'y' else head; ws.column_dimensions[get_column_letter(j)].width = w
    ws.row_dimensions[1].height = 40
    for i, (_, r) in enumerate(mine.iterrows(), start=2):
        vals = [i - 1, r.ID, val(r.Group), r['Why third author'], yr(r.Year), r.Authors, r.Title, val(r['Journal / series']), val(r.DOI), f'{r.ID}.pdf',
                r.A, qs(r, 'A'), val(r.DECISION_A), val(r.CODE_A), val(r.WHERE_A), val(r.NOTES_A),
                r.B, qs(r, 'B'), val(r.DECISION_B), val(r.CODE_B), val(r.WHERE_B), val(r.NOTES_B)]
        for j, v in enumerate(vals, start=1):
            cc = ws.cell(i, j, v); cc.font = reg; cc.fill = grey; cc.alignment = wrap
        for j in range(23, 28):
            ws.cell(i, j).fill = yel; ws.cell(i, j).font = reg; ws.cell(i, j).alignment = wrap
        W, X, Y, Z, AA = [f'{col}{i}' for col in ['W', 'X', 'Y', 'Z', 'AA']]
        ws.cell(i, 28, f'=IF({W}="","",IF(AND({W}="Exclude",{X}=""),"Add CODE",IF(AND({W}<>"Exclude",{X}<>""),"Remove CODE",IF(OR({Y}="",{Z}="",{AA}=""),"Add WHERE, REASON and DATE","OK"))))').font = reg
    last = len(mine) + 1
    for rng_, lst in [(f'W2:W{last}', 'Include,Exclude,Not retrieved'), (f'X2:X{last}', 'F1,F2,F3,F4,F5')]:
        dv = DataValidation(type='list', formula1=f'"{lst}"', allow_blank=True); dv.add(rng_); ws.add_data_validation(dv)
    ws.freeze_panes = 'C2'
    if CRIT is not None:
        w3 = wb.create_sheet('Criteria (protocol)')
        for row in CRIT.iter_rows():
            for cell in row:
                n = w3.cell(cell.row, cell.column, cell.value); n.font = Font(name='Arial', bold=cell.font.bold); n.alignment = wrap
        w3.column_dimensions['A'].width = 30; w3.column_dimensions['B'].width = 120
    wb.save(os.path.join(OUT, f'FULLTEXT_ADJUDICATION_person_{p}.xlsx'))

# ---------- coordinator results workbook
wb = Workbook(); ws = wb.active; ws.title = 'Results'
names = ['Order', 'ID', 'Same study', 'Year', 'Authors', 'Title', 'Reader A', 'A decision', 'A code', 'A unsure', 'Reader B', 'B decision', 'B code', 'B unsure',
         'Status', 'Why third author', 'Third author', 'Third author decision (paste)', 'Third author code (paste)', 'FINAL DECISION', 'FINAL CODE']
for j, h in enumerate(names, start=1):
    cc = ws.cell(1, j, h); cc.font = bold; cc.fill = yel if 'paste' in h else head; cc.alignment = Alignment(wrap_text=True)
for i, (_, r) in enumerate(c.iterrows(), start=2):
    vals = [r.Order, r.ID, val(r.Group), yr(r.Year), r.Authors, r.Title, r.A, val(r.DECISION_A), val(r.CODE_A), val(r.UNSURE_A), r.B, val(r.DECISION_B), val(r.CODE_B), val(r.UNSURE_B),
            r.Status, r['Why third author'] or None, val(r['Third author'])]
    for j, v in enumerate(vals, start=1): ws.cell(i, j, v).font = reg
    ws.cell(i, 20, f'=IF(P{i}="",H{i},IF(R{i}="","PENDING",R{i}))').font = reg
    ws.cell(i, 21, f'=IF(P{i}="",IF(H{i}="Exclude",I{i},""),IF(R{i}="","",S{i}))').font = reg
for j, wdt in enumerate([7, 8, 16, 6, 22, 50, 8, 10, 7, 7, 8, 10, 7, 7, 15, 34, 9, 14, 12, 14, 10], start=1):
    ws.column_dimensions[get_column_letter(j)].width = wdt
ws.freeze_panes = 'C2'; last = len(c) + 1
R = lambda col: f'Results!${col}$2:${col}${last}'
s = wb.create_sheet('Agreement', 0)
s['A1'] = 'FULL-TEXT ASSESSMENT: agreement between the two readers (stage 8)'; s['A1'].font = Font(name='Arial', bold=True, size=12)
s['A2'] = 'All numbers are formulas on the sheet "Results".'
lines = [('Records assessed (retrieved)', f'=COUNTA({R("B")})'),
         ('Both readers gave a decision', f'=COUNTIFS({R("H")},"?*",{R("L")},"?*")'),
         ('Both Include', f'=COUNTIFS({R("H")},"Include",{R("L")},"Include")'),
         ('Both Exclude', f'=COUNTIFS({R("H")},"Exclude",{R("L")},"Exclude")'),
         ('A Include, B Exclude', f'=COUNTIFS({R("H")},"Include",{R("L")},"Exclude")'),
         ('A Exclude, B Include', f'=COUNTIFS({R("H")},"Exclude",{R("L")},"Include")'),
         ('Observed agreement', '=(B6+B7)/B5'),
         ('Expected agreement', '=((B6+B8)/B5)*((B6+B9)/B5)+((B7+B9)/B5)*((B7+B8)/B5)'),
         ("Cohen's kappa (include vs exclude)", '=(B10-B11)/(1-B11)'),
         ('', ''),
         ('Records to the third author', f'=COUNTIF({R("P")},"?*")'),
         ('   of which disagreements', f'=COUNTIF({R("O")},"Disagree")'),
         ('   of which a reader gave no decision', f'=COUNTIF({R("O")},"Missing decision")'),
         ('   of which agreed, but UNSURE, an invalid row, or different exclusion codes', f'=COUNTIFS({R("O")},"Agree",{R("P")},"?*")'),
         ('Third-author decisions still pending', f'=COUNTIF({R("T")},"PENDING")'),
         ('', ''),
         ('FINAL (updates as third-author decisions are pasted)', ''),
         ('Included (records)', f'=COUNTIF({R("T")},"Include")'),
         ('Excluded (records)', f'=COUNTIF({R("T")},"Exclude")'),
         ('   F1', f'=COUNTIFS({R("T")},"Exclude",{R("U")},"F1")'),
         ('   F2', f'=COUNTIFS({R("T")},"Exclude",{R("U")},"F2")'),
         ('   F3', f'=COUNTIFS({R("T")},"Exclude",{R("U")},"F3")'),
         ('   F4', f'=COUNTIFS({R("T")},"Exclude",{R("U")},"F4")'),
         ('   F5', f'=COUNTIFS({R("T")},"Exclude",{R("U")},"F5")'),
         ('Not retrieved after all (wrong or incomplete file)', f'=COUNTIF({R("T")},"Not retrieved")')]
for i, (x, y) in enumerate(lines, start=4):
    s.cell(i, 1, x).font = bold if x and not x.startswith('   ') else reg
    if y: s.cell(i, 2, y).font = reg
for cell in ['B10', 'B11']: s[cell].number_format = '0.0%'
s['B12'].number_format = '0.00'
s.column_dimensions['A'].width = 52; s.column_dimensions['B'].width = 14
s['D4'] = 'Third author workload'; s['D4'].font = bold
for k, p in enumerate(range(1, 6), start=5):
    s.cell(k, 4, f'person {p}'); s.cell(k, 5, f'=COUNTIF({R("Q")},{p})')
s['D11'] = 'Agreed decisions are final; records in "Why third author" take the third author\'s decision (paste it into columns R and S of Results).'
s.column_dimensions['D'].width = 30
wb.save(os.path.join(OUT, 'FULLTEXT_RESULTS_coordinator.xlsx'))
c.to_pickle(os.path.join(OUT, '..', 'compare.pkl'))
print('to third', int(c['To third'].sum()), 'load', load_)
print(c.Status.value_counts().to_dict())
