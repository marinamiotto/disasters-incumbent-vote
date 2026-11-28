"""Collect the deduplication outputs in one Excel workbook for reading and checking.
Usage: python dedup_xlsx.py <dedup output dir> <date>"""
import sys
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

d, date = sys.argv[1:3]
rd = lambda n: pd.read_csv(f"{d}/{n}_{date}.csv", dtype=str, keep_default_na=False)
k, l, m = rd("records_dedup"), rd("duplicates_log"), rd("check_manual")
summ = open(f"{d}/dedup_summary_{date}.txt").read().splitlines()
na = k[k["Abstract presente"] == "NO"][["ID", "Fonti", "Ricerche", "Tipo", "Anno", "Autori", "Titolo",
                                        "Rivista / serie", "DOI", "URL"]]
R = [("R1", "Stesso DOI e titoli simili (>= 85); nessuno dei due e' una nota di correzione/ritrattazione"),
     ("R2", "Stesso identificativo di repository (SSRN, arXiv, HAL, RePEc)"),
     ("R3a", "Pubblicati: stesso titolo, primo autore e prima pagina, anno +-1"),
     ("R3b", "Pubblicati: stesso titolo e primo autore, pagina mancante, sede compatibile, stesso anno (+-1 solo tra fonti diverse)"),
     ("R4", "Letteratura grigia: stesso titolo, autore, anno e abstract identico"),
     ("R5", "Pubblicati: stesso titolo, sede, volume e prima pagina (autori scritti diversamente)"),
     ("R6", "Google Scholar: stesso risultato salvato due volte (titolo, autore, anno e sede identici)"),
     ("R7", "Pubblicati: titolo quasi identico (>= 95), stesso primo autore, sede e anno compatibili"),
     ("M", "Coppia segnalata e giudicata DUPLICATO dopo la lettura dei due record (foglio Controllo manuale)")]
first = l["Regola"].str.split(" ").str[0]
rules = pd.DataFrame([(r, t, int((first == r).sum())) for r, t in R],
                     columns=["Regola", "Descrizione", "Record rimossi (regola principale)"])
with pd.ExcelWriter(f"{d}/dedup_{date}.xlsx", engine="openpyxl") as w:
    pd.DataFrame({"Riepilogo": summ}).to_excel(w, sheet_name="Riepilogo", index=False)
    rules.to_excel(w, sheet_name="Regole", index=False)
    k.to_excel(w, sheet_name="Record unici", index=False)
    l.to_excel(w, sheet_name="Duplicati rimossi", index=False)
    m.to_excel(w, sheet_name="Controllo manuale", index=False)
    na.to_excel(w, sheet_name="Senza abstract", index=False)
    for ws in w.book.worksheets:
        ws.freeze_panes = "A2"
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="305496")
            c.alignment = Alignment(wrap_text=True, vertical="top")
        for i, col in enumerate(ws.columns, 1):
            mx = max(len(str(c.value or "")) for c in list(col)[:200])
            ws.column_dimensions[get_column_letter(i)].width = min(max(10, mx * 0.9), 60)
        ws.auto_filter.ref = ws.dimensions
print("ok")
