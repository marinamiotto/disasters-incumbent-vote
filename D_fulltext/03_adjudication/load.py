import pandas as pd
NAMES=['Q1','Q2','Q3','Q4','RETR','DECISION','CODE','WHERE','TAG','UNSURE','NOTES']
def load(path='in'):
    out=[]
    for p in range(1,6):
        d=pd.read_excel(f'{path}/p{p}.xlsx','Records')
        x=d.iloc[:,[0,1,2]].copy(); x.columns=['Order','ID','Same study']
        for j,n in enumerate(NAMES): x[n]=d.iloc[:,12+j]
        x['Person']=p; out.append(x)
    return pd.concat(out,ignore_index=True)
def firstN(r):
    for q,c in zip(['Q1','Q2','Q3','Q4'],['F1','F2','F3','F4']):
        if r[q]=='N': return c
    return 'F5' if r['RETR']=='Y' else ''
def check(r):
    if pd.isna(r.DECISION): return 'No decision'
    if r.DECISION=='Include':
        bad=[q for q in ['Q1','Q2','Q3','Q4'] if r[q]!='Y']
        if bad or r.RETR=='Y': return 'Include but '+','.join(bad)+' not Y'
        if pd.notna(r.CODE): return 'Include with CODE'
        return 'OK'
    if pd.isna(r.CODE): return 'Exclude without CODE'
    e=firstN(r)
    if e=='' : return 'Exclude with no N'
    if e!=r.CODE: return f'CODE {r.CODE} but first N is {e}'
    return 'OK'
