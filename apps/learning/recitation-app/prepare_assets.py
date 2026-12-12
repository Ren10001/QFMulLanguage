from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
html=(ROOT/'ui/index.html').read_text(encoding='utf-8')
for marker,path in [('STYLE','style.css'),('ENGINE','engine.js'),('APP','app.js')]:
 html=html.replace('/*'+marker+'*/',(ROOT/'ui'/path).read_text(encoding='utf-8'))
bank=json.loads((ROOT/'assets/bank.json').read_text(encoding='utf-8'))
html=html.replace('/*BANK*/','const BANK='+json.dumps(bank,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+';')
(ROOT/'assets/index.html').write_text(html,encoding='utf-8')
print('Prepared self-contained interface:',len(html.encode('utf-8')),'bytes')
