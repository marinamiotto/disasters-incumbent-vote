"""Integrity check of one AI screening output (protocol, Stage 6: "a script checks that every
identifier appears exactly once and that every field holds an allowed value").

Usage:
  python check_ai_output.py <input batch .csv> <AI output .txt>

It prints every problem it finds and, if some records are missing or invalid, writes
<output name>_RERUN.csv with just those records, ready to be screened again in a NEW conversation.
"""
import csv, sys, os

inp, out = sys.argv[1], sys.argv[2]
with open(inp, encoding='utf-8', newline='') as f:
    records = list(csv.DictReader(f))
ids = [r['ID'] for r in records]

lines = [l.strip() for l in open(out, encoding='utf-8').read().splitlines()]
lines = [l for l in lines if l and not l.startswith('```')]
problems, seen, bad = [], {}, set()
header = 'ID;Q1;Q2;Q3;DECISION;CODE;TAG;REASON'
if not lines or lines[0].replace(' ', '') != header.replace(' ', ''):
    problems.append('first line is not the expected header: ' + header)
else:
    lines = lines[1:]

for n, l in enumerate(lines, start=2):
    f = l.split(';')
    if len(f) != 8:
        problems.append(f'line {n}: {len(f)} fields instead of 8 -> {l[:80]}')
        if f and f[0] in ids: bad.add(f[0])
        continue
    rid, q1, q2, q3, dec, code, tag, reason = [x.strip() for x in f]
    if rid not in ids:
        problems.append(f'line {n}: ID {rid} is not in the input file'); continue
    if rid in seen:
        problems.append(f'line {n}: ID {rid} appears more than once'); bad.add(rid)
    seen[rid] = True
    err = []
    for q in (q1, q2, q3):
        if q not in ('Y', 'N', '?'): err.append(f'question value {q!r}')
    if dec not in ('I', 'U', 'E'): err.append(f'DECISION {dec!r}')
    if tag not in ('review', 'version', 'none'): err.append(f'TAG {tag!r}')
    qs = [q1, q2, q3]
    if dec == 'I' and qs != ['Y', 'Y', 'Y']: err.append('I but not Y on all three')
    if dec == 'E':
        if 'N' not in qs: err.append('E without a clear N')
        else:
            first = ['T1', 'T2', 'T3'][qs.index('N')]
            if code != first: err.append(f'CODE {code!r} but the first N gives {first}')
    if dec in ('I', 'U') and code: err.append('CODE filled but DECISION is not E')
    if dec == 'U' and 'N' in qs: err.append('U although a question is N (rule says E)')
    if not reason: err.append('empty REASON')
    if err:
        problems.append(f'line {n} ({rid}): ' + '; '.join(err)); bad.add(rid)

missing = [i for i in ids if i not in seen]
if missing:
    problems.append(f'{len(missing)} record(s) missing from the output: ' + ', '.join(missing))

print(f'input records: {len(ids)}   output lines: {len(lines)}   distinct IDs returned: {len(seen)}')
if problems:
    print('PROBLEMS:'); [print('  -', p) for p in problems]
    redo = set(missing) | bad
    rerun = os.path.splitext(out)[0] + '_RERUN.csv'
    with open(rerun, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=records[0].keys()); w.writeheader()
        for r in records:
            if r['ID'] in redo: w.writerow(r)
    print(f'-> {len(redo)} record(s) written to {os.path.basename(rerun)}: screen them again in a NEW conversation and log the re-run.')
else:
    print('OK: every record appears exactly once and every field is valid.')
