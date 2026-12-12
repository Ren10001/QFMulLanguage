from pathlib import Path
import urllib.request,zipfile
R=Path(__file__).resolve().parent/'reference'
p=R/'wordnet.zip'
if not p.exists():
 with urllib.request.urlopen('https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip',timeout=120)as r:p.write_bytes(r.read())
with zipfile.ZipFile(p)as z:z.extractall(R/'wordnet-data')
print('WordNet corpus ready')
