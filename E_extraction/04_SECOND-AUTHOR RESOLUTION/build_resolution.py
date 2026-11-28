"""Stage 9 comparison: human vs AI extraction, field by field; agreement statistics; second-author resolution sheets.
Usage: python -I build_resolution.py <out dir>   (inputs listed in PEOPLE below)
Second authors: never the study's extractor; studies shuffled with numpy.random.default_rng(202611245) and dealt to the
eligible author with the fewest discrepancies so far, studies with most discrepancies first (ties: lowest number)."""
import sys, os, glob, collections, numpy as np, openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter as L
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
PEOPLE = {1: ('GP', 'EXTRACTION_person_1.xlsx', 'AI runs person 1'),
          2: ('JM', 'EXTRACTION_person_2.xlsx', 'AI runs person 2'),
          3: ('ES', 'EXTRACTION_person_3.xlsx', 'AI runs person 3'),
          4: ('FC', 'EXTRACTION_person_4.xlsx', 'AI runs person 4'),
          5: ('MM', 'EXTRACTION_person_5.xlsx', 'AI runs person 5')}
INIT = {1: 'GP', 2: 'JM', 3: 'ES', 4: 'FC', 5: 'MM'}
CAT = ['Publication type','Peer-reviewed (0/1)','Language of full text','Translated (0/1)','Incumbent office level','Election level analysed','Use in synthesis (Y/N)','Hazard family','Hazard type','Exposure measure','Wildfire cause','Incumbent refers to','Method','Data level','Post-event controls (0/1)','Metric','Stars only (0/1)','Direction','Significance','Sign reversed (0/1)','Author contact needed (0/1)']
NUM = ['Units (n)','Observations (n)','Estimate as reported','SE reported','t or z statistic','CI lower','CI upper','CI level','Exact p-value']
OTHER = ['Country','Election date (YYYY-MM)','Event date (YYYY-MM)','Months from event to election','Table','Page']   # compared, listed, not in kappa
FREE = ['Exposure definition and unit','Incumbent definition used by the study','Column','Why this specification','Notes']  # shown for context only
DEFAULT0 = {'Stars only (0/1)', 'Sign reversed (0/1)', 'Author contact needed (0/1)', 'Translated (0/1)'}   # empty = 0 (sheet default)
def norm(x, f=''):
    if f in DEFAULT0 and (x is None or str(x).strip().upper() in ('', 'NA')): return '0'
    if x is None: return ''
    s = str(x).strip()
    if s.upper() in ('NA', 'N/A', '-', 'NONE'): return ''
    if f == 'Table': s = s.lower().replace('table', '').strip()
    if f == 'Country': s = s.split('(')[0].strip()
    try: return '%g' % float(s.replace(',', ''))
    except: return s.lower()
def est(x):
    try: return str(int(float(x)))
    except: return str(x).strip()
hum, ai, owner = {}, {}, {}
for p, (ini, xl, aid) in PEOPLE.items():
    ws = openpyxl.load_workbook(xl, data_only=True)['Extraction']; rows = list(ws.iter_rows(values_only=True)); H = list(rows[0])
    for r in rows[1:]:
        if r[0]:
            d = dict(zip(H, r)); k = (str(r[0]).strip(), est(d['Estimate no.'])); hum[k] = d; owner[k[0]] = p
    for f in sorted(glob.glob(os.path.join(aid, '*.txt'))):
        lines = [l for l in open(f, encoding='utf-8').read().split('\n') if l.strip()]
        h = lines[0].split('|')
        for l in lines[1:]:
            v = l.split('|'); assert len(v) == len(h), f
            d = dict(zip(h, v)); sid = d['Study ID'].strip()
            ai[(sid, est(d['Estimate no.']))] = d; owner.setdefault(sid, p)
studies = sorted(owner)
# ---------- second authors
# ---------- agreement (matched rows)
matched = sorted(set(hum) & set(ai))
def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n; ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return po, (None if pe == 1 else (po - pe) / (1 - pe))
agree = []
for f in CAT:
    a = [norm(hum[k].get(f), f) for k in matched]; b = [norm(ai[k].get(f), f) for k in matched]; po, kp = kappa(a, b)
    agree.append((f, 'categorical', len(a), sum(x != y for x, y in zip(a, b)), po, kp))
for f in NUM + OTHER:
    a = [norm(hum[k].get(f), f) for k in matched]; b = [norm(ai[k].get(f), f) for k in matched]
    agree.append((f, 'numeric' if f in NUM else 'other', len(a), sum(x != y for x, y in zip(a, b)), sum(x == y for x, y in zip(a, b)) / len(a), None))
A = []; B = []
for f in CAT: A += [f + norm(hum[k].get(f), f) for k in matched]; B += [f + norm(ai[k].get(f), f) for k in matched]
pooled = kappa(A, B)
nm = sum(norm(hum[k].get(f), f) == norm(ai[k].get(f), f) for f in NUM for k in matched); nt = len(NUM) * len(matched)
# ---------- discrepancies
disc = []
for k in matched:
    for f in CAT + NUM + OTHER:
        if norm(hum[k].get(f), f) != norm(ai[k].get(f), f):
            disc.append(dict(study=k[0], est=k[1], field=f, human=hum[k].get(f), ai=ai[k].get(f)))
for k in sorted(set(hum) - set(ai)): disc.append(dict(study=k[0], est=k[1], field='WHOLE ROW (only in the human extraction)', human='row present', ai='row absent'))
for k in sorted(set(ai) - set(hum)): disc.append(dict(study=k[0], est=k[1], field='WHOLE ROW (only in the AI extraction)', human='row absent', ai='row present: Use in synthesis = %s, estimate %s %s' % (ai[k].get('Use in synthesis (Y/N)'), ai[k].get('Estimate as reported'), ai[k].get('Metric'))))
ndisc = collections.Counter(d['study'] for d in disc)
rng = np.random.default_rng(202611245); order = list(rng.permutation(studies)); load = {p: 0 for p in PEOPLE}; second = {}
for st in sorted(order, key=lambda x: -ndisc.get(x, 0)):   # largest first, random order within ties
    cand = sorted([p for p in PEOPLE if p != owner[st]], key=lambda p: (load[p], p)); second[st] = cand[0]; load[cand[0]] += ndisc.get(st, 0)
for d in disc: d['extractor'] = owner[d['study']]; d['second'] = second[d['study']]
hdr_font = Font(name='Arial', bold=True, color='FFFFFF'); hdr_fill = PatternFill('solid', fgColor='1F4E78'); yel = PatternFill('solid', fgColor='FFF2CC'); base = Font(name='Arial', size=10)
def sheet(ws, headers, widths):
    for i, (h, w) in enumerate(zip(headers, widths), 1):
        c = ws.cell(1, i, h); c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(wrap_text=True, vertical='top'); ws.column_dimensions[L(i)].width = w
    ws.freeze_panes = 'A2'
def ctx(k, f):
    h = hum.get(k, {}); a = ai.get(k, {})
    return ('HUMAN: ' + str(h.get(f) or '') + '\nAI: ' + str(a.get(f) or ''))[:1500]
RCOLS = ['No.', 'Study ID', 'Estimate no.', 'Field', 'Human value', 'AI value', 'Human: table / column / page', 'AI: table / column / page', 'DECISION (Human / AI / Other)', 'Final value (only if Other)', 'Reason (one line, with page)', 'Unclear: send to third author (Y)', 'Second author (initials)']
RW = [6, 10, 9, 26, 28, 28, 22, 22, 16, 22, 40, 14, 12]
for p in PEOPLE:
    wb = Workbook(); rm = wb.active; rm.title = 'Read me'
    mine = [d for d in disc if d['second'] == p]
    mystudies = sorted({d['study'] for d in mine} | {s for s in studies if second[s] == p})
    txt = [('SECOND-AUTHOR RESOLUTION (stage 9): person %d (%s)' % (p, INIT[p]), ''),
           ('What this is', 'Every field where the human extraction and the AI extraction of a study differ, for the %d studies assigned to you as second author (never your own). You decide which value is right by checking the full text.' % len(mystudies)),
           ('PDFs', 'Drive > DATA EXTRACTION (stage 9) > SECOND-AUTHOR RESOLUTION (stage 9) > RESOLUTION BY SECOND AUTHOR > RESOLUTION_PDF_person_%d: one PDF per study on this sheet, named <Study ID>.pdf (the main report). Other versions of a study are used only for information missing from the main report.' % p),
           ('How', '1) Open the PDF at the table/page shown. 2) DECISION: Human, AI, or Other (then write the correct value in "Final value"). 3) Reason: one line with the page. 4) If you cannot decide, write Y in "Unclear": a third author decides. 5) Your initials.'),
           ('Rules', 'The protocol extraction rules apply (headline specification with pre-event controls only; first election after the event; party of the head of the executive; sign reversed only for exact complements; SE priority: SE, t/z, CI, exact p, stars only; continuous exposure: estimate and SE fields empty). NA and empty are the same.'),
           ('Whole rows', 'A row present in only one extraction: DECISION = Keep (the row stays) or Drop (it is removed). Extra rows are allowed only for another election level (Use in synthesis = N) or for separate events or countries with no pooled estimate.'),
           ('Do not', 'Change the two extractions. Only fill the yellow columns.'),
           ('Studies', ', '.join(mystudies))]
    for i, (a, b) in enumerate(txt, 1):
        rm.cell(i, 1, a).font = Font(name='Arial', bold=True); rm.cell(i, 2, b).font = base; rm.cell(i, 2).alignment = Alignment(wrap_text=True, vertical='top')
    rm.column_dimensions['A'].width = 18; rm.column_dimensions['B'].width = 120
    ws = wb.create_sheet('Discrepancies'); sheet(ws, RCOLS, RW)
    for n, d in enumerate(sorted(mine, key=lambda d: (d['study'], d['est'])), 1):
        k = (d['study'], d['est']); h = hum.get(k, {}); a = ai.get(k, {})
        tp = lambda x: ' / '.join(str(x.get(f) or '') for f in ('Table', 'Column', 'Page')) if x else ''
        vals = [n, d['study'], d['est'], d['field'], d['human'], d['ai'], tp(h), tp(a), None, None, None, None, None]
        for i, v in enumerate(vals, 1):
            c = ws.cell(n + 1, i, v if v not in ('', None) else (None if i > 8 else '(empty)')); c.font = base; c.alignment = Alignment(wrap_text=True, vertical='top')
            if i >= 9: c.fill = yel
    last = max(2, len(mine) + 1)
    dv = DataValidation(type='list', formula1='"Human,AI,Other,Keep,Drop"', allow_blank=True); dv.add(f'I2:I{last}'); ws.add_data_validation(dv)
    dv2 = DataValidation(type='list', formula1='"Y"', allow_blank=True); dv2.add(f'L2:L{last}'); ws.add_data_validation(dv2)
    cx = wb.create_sheet('Context (both extractions)'); sheet(cx, ['Study ID', 'Estimate no.'] + FREE, [10, 9, 45, 45, 25, 60, 80]); r = 2
    for k in sorted({(d['study'], d['est']) for d in mine}):
        cx.cell(r, 1, k[0]); cx.cell(r, 2, k[1])
        for i, f in enumerate(FREE, 3):
            c = cx.cell(r, i, ctx(k, f)); c.alignment = Alignment(wrap_text=True, vertical='top'); c.font = base
        r += 1
    wb.save(os.path.join(OUT, 'RESOLUTION_second_author_person_%d.xlsx' % p))
# ---------- coordinator workbook
wb = Workbook(); s = wb.active; s.title = 'Agreement'
s['A1'] = 'HUMAN vs AI EXTRACTION: agreement (stage 9), all five extractors'; s['A1'].font = Font(name='Arial', bold=True, size=12)
info = [('Studies compared', len(studies)), ('Rows in both extractions (matched)', len(matched)), ('Rows only in the human extraction', len(set(hum) - set(ai))), ('Rows only in the AI extraction', len(set(ai) - set(hum))),
        ("Pooled Cohen's kappa, categorical fields", round(pooled[1], 3)), ('Pooled agreement, categorical fields', round(pooled[0], 3)),
        ('Exact matches, numerical fields (estimates, SEs, sample sizes)', '%d / %d = %.1f%%' % (nm, nt, 100 * nm / nt)), ('Discrepancies sent to second authors', len(disc)),
        ('Note', 'NA and empty are treated as the same value; in the 0/1 fields Stars only, Sign reversed, Author contact needed and Translated an empty cell counts as 0 (the sheet default); Country is compared without the text in brackets. Free-text fields (definitions, notes, why this specification, column) are shown for context and not compared.')]
for i, (a, b) in enumerate(info, 3): s.cell(i, 1, a).font = Font(name='Arial', bold=True); s.cell(i, 2, b).font = base
r0 = len(info) + 5
for i, h in enumerate(['Field', 'Type', 'Rows compared', 'Discrepancies', 'Agreement (share)', "Cohen's kappa"], 1):
    c = s.cell(r0, i, h); c.font = hdr_font; c.fill = hdr_fill
for j, (f, t, n, dn, po, kp) in enumerate(agree, r0 + 1):
    for i, v in enumerate([f, t, n, dn, round(po, 3), None if kp is None else round(kp, 3)], 1): s.cell(j, i, v).font = base
    s.cell(j, 5).number_format = '0.0%'
for c, w in zip('ABCDEF', [55, 14, 14, 14, 16, 14]): s.column_dimensions[c].width = w
a2 = wb.create_sheet('Second authors'); sheet(a2, ['Study ID', 'Extractor', 'Second author', 'Discrepancies'], [12, 12, 14, 14])
cnt = collections.Counter(d['study'] for d in disc)
for j, st in enumerate(studies, 2):
    for i, v in enumerate([st, INIT[owner[st]], INIT[second[st]], cnt.get(st, 0)], 1): a2.cell(j, i, v).font = base
a3 = wb.create_sheet('All discrepancies'); sheet(a3, ['Study ID', 'Estimate no.', 'Field', 'Human value', 'AI value', 'Extractor', 'Second author'], [10, 9, 30, 35, 35, 10, 12])
for j, d in enumerate(sorted(disc, key=lambda d: (d['study'], d['est'])), 2):
    for i, v in enumerate([d['study'], d['est'], d['field'], d['human'], d['ai'], INIT[d['extractor']], INIT[d['second']]], 1):
        c = a3.cell(j, i, None if v is None else str(v)); c.font = base; c.alignment = Alignment(wrap_text=True, vertical='top')
wb.save(os.path.join(OUT, 'EXTRACTION_COMPARISON_coordinator.xlsx'))
print('studies', len(studies), 'matched', len(matched), 'disc', len(disc), 'pooled', pooled, 'num', nm, nt)
print('second-author load', collections.Counter(second.values()), 'disc per second', collections.Counter(d['second'] for d in disc))
