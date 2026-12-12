from pathlib import Path
import json,shutil
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'recitation-app';R=ROOT/'reference';A=ROOT/'assets';release=ROOT/'release/v1.1.2';release.mkdir(parents=True,exist_ok=True)
parts=['重庆高中英语青峰背诵检查 1.1.2\n应用内词表、词形和参考释义基于ECDICT（MIT）；核心范围按《普通高中英语课程标准日常修订版（2017年版2025年修订）》附录2核对，公开PDF镜像来源见sources.json。课标原文中的近3100个主词条按原合并写法提取为3099行，再拆分词形并合并英美拼写。\n\n例句来自Tatoeba，经ManyThings筛选，CC BY 2.0 France。应用逐例保留作者、句号ID与署名。中文做了简体转换。部分词典英文语境来自Princeton WordNet 3.0，保留许可。青峰原创句子和讲解均明确标注，没有标作高考真题。\n\n词典：https://github.com/skywind3000/ECDICT\n双语例句：https://www.manythings.org/anki/ 与 https://tatoeba.org\nTatoeba许可：https://creativecommons.org/licenses/by/2.0/fr/\nWordNet：https://wordnet.princeton.edu/\n识别模型：https://github.com/FunAudioLLM/SenseVoice\n运行库：https://github.com/k2-fsa/sherpa-onnx\n全部单词音频为本机Microsoft Zira离线合成，内置美式合成语音。表扬音频为Microsoft Huihui离线合成。\n']
parts.append('人教新教材同步索引：必修第一至第三册、选择性必修第一至第四册。教材与单元名称版权归人民教育出版社等权利人。以原教材单元词表页核对归属，未复制教材正文、插图、录音或原书例句。社区词表来自lilinji/English（commit 6996d60339f21501efb7796a959165e083b5a7f5），只作个人非商业学习参考，不能视为官方授权词库。英文词条用于索引；缺少词典数据时以简短词义、音标作参考。精确来源和SHA256见配套教材同步核对文件。新增英文语境为青峰原创、Tatoeba或WordNet，逐条标注。')
for name in ['SHERPA-LICENSE.txt','SENSEVOICE-LICENSE.txt','ONNXRUNTIME-LICENSE.txt','KOTLIN-LICENSE.txt']:parts.append(name+'\n'+(OLD/'vendor'/name).read_text(encoding='utf-8'))
parts.append('ECDICT\n'+(R/'ECDICT-LICENSE.txt').read_text(encoding='utf-8'))
parts.append('Princeton WordNet\n'+(R/'wordnet-data/wordnet/LICENSE').read_text(encoding='utf-8'))
(A/'NOTICE.txt').write_text('\n\n'.join(parts),encoding='utf-8')
shutil.copyfile(A/'NOTICE.txt',release/'开源许可与词库来源.txt')
bank=json.loads((A/'bank.json').read_text(encoding='utf-8'))
(release/'词表覆盖核对.json').write_text(json.dumps({'statistics':bank['statistics'],'note':bank['notice'],'sources':bank['sources'],'curriculumRows':bank['curriculumRows']},ensure_ascii=False,indent=2),encoding='utf-8')
(release/'人教新教材同步核对.json').write_text(json.dumps({'statistics':bank['statistics'],'sources':bank['textbookSources'],'books':bank['textbooks']},ensure_ascii=False,indent=2),encoding='utf-8')
print('Prepared notices and curriculum coverage report')
