"""Merge the Web of Science RIS exports (records 1-1000 and 1001-1203): normalise line endings
and drop duplicates by WOS accession number. Usage: python merge_wos.py part1.ris part2.ris out.ris"""
import re, sys
recs=[]; seen=set(); dup=[]
for fn in sys.argv[1:-1]:
    t=open(fn,encoding='utf-8-sig').read().replace('\r\n','\n').replace('\r','\n')
    for r in re.split(r'\nER  -[^\n]*\n?', t):
        if not r.strip(): continue
        m=re.search(r'WOS:[0-9A-Z]+', r); k=m.group(0)
        if k in seen: dup.append(k); continue
        seen.add(k); recs.append(r.strip('\n')+'\nER  - \n')
open(sys.argv[-1],'w',encoding='utf-8').write('\n'.join(recs))
print('records', len(recs), 'dups removed', dup)
