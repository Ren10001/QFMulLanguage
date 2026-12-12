"""Copy audited native speech transport and offline Jyutping assets into the studio APK."""
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parent
source=ROOT.parent.parent/'learning'/'cantonese-app'
target=ROOT/'mobile'
java=target/'src/cn/study/yuestudio'
java.mkdir(parents=True,exist_ok=True)
for name in ('EdgeToken.java','EdgeConstants.java','MicrosoftSpeech.java'):
    if (java/name).exists():
        continue
    text=(source/'src/cn/study/cantonese'/name).read_text(encoding='utf-8')
    (java/name).write_text(text.replace('package cn.study.cantonese;','package cn.study.yuestudio;'),encoding='utf-8')
assets=target/'assets/vendor'
assets.mkdir(parents=True,exist_ok=True)
for name in ('to-jyutping.js','MicrosoftSpeech.LICENSE.txt','Java-WebSocket.LICENSE.txt','slf4j.LICENSE.txt'):
    shutil.copyfile(source/'assets/vendor'/name,assets/name)
for file in (source/'assets/vendor').glob('*.LICENSE.txt'):
    if 'jyut' in file.name.lower(): shutil.copyfile(file,assets/file.name)
print('Prepared native speech source and offline Jyutping assets.')
