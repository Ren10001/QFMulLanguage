from pathlib import Path
import sys,json,re,hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from bs4 import BeautifulSoup
from opencc import OpenCC
from pypinyin import pinyin,Style
cc=OpenCC('t2s')
bank=json.loads((ROOT.parent/'android-app/diagnostic/curriculum.json').read_text(encoding='utf-8'))
sources={r['number']:r for r in json.loads((ROOT/'reference/sources.json').read_text(encoding='utf-8'))}
BOUNDS={
2:('古之学者必有师','其可怪也欤'),3:('壬戌之秋','不知东方之既白'),4:('泰山之阳','而半山居雾若带然'),5:('静女其姝','美人之贻'),6:('涉江采芙蓉','忧伤以终老'),7:('对酒当歌','天下归心'),8:('少无适俗','复得返自然'),9:('海客谈瀛洲','使我不得开心颜'),10:('风急天高','潦倒新停浊酒杯'),11:('子路率尔而对','咏而归'),12:('臣闻吏议逐客','此所谓藉寇兵而赍盗粮者也'),13:('臣闻求木之长者','何必劳神苦思'),14:('某启','不任区区向往之至'),15:('六王毕','亦使后人而复哀后人也'),16:('六国破灭','是又在六国下矣'),17:('浔阳江头夜送客','江州司马青衫湿'),18:('大江东去','一尊还酹江月'),19:('千古江山','尚能饭否'),20:('寻寻觅觅','怎一个愁字了得'),22:('大学之道','则近道矣'),23:('孟子曰','不用者也'),24:('惠子谓庄子曰','蓬之心也夫'),25:('岂曰无衣','与子偕行'),26:('春江潮水连海平','落月摇情满江树'),27:('君不见','与尔同销万古愁'),28:('丞相祠堂何处寻','长使英雄泪满襟'),29:('舍南舍北皆春水','隔篱呼取尽馀杯'),30:('昔闻洞庭水','凭轩涕泗流'),31:('屈平疾王听之不聪也','虽与日月争光可也'),32:('武字子卿','须发尽白'),33:('秦孝公','仁义不施而攻守之势异也'),34:('呜呼','岂独伶人也哉'),35:('郭橐驼','传其事以为官戒也'),36:('水经','盖叹郦元之简'),37:('汉家烟尘','至今犹忆李将军'),38:('吴丝蜀桐','露脚斜飞湿寒兔'),39:('小山重叠金明灭','双双金鹧鸪'),40:('锦瑟无端','只是当时已惘然'),41:('氓之蚩蚩','亦已焉哉'),42:('长太息以掩涕兮','余不忍为此态也'),43:('臣密言','谨拜表以闻'),44:('项脊轩','今已亭亭如盖矣'),45:('永和九年','亦将有感于斯文'),46:('余家贫','乐夫天命复奚疑'),47:('噫','侧身西望长咨嗟'),49:('东南形胜','归去凤池夸'),50:('淮左名都','年年知为谁生'),51:('春花秋月何时了','恰似一江春水向东流'),52:('纤云弄巧','又岂在朝朝暮暮'),53:('早岁那知世事艰','千载谁堪伯仲间'),54:('世味年来薄似纱','犹及清明可到家'),55:('登临送目','后庭遗曲'),56:('十年生死两茫茫','明月夜'),57:('楚天千里清秋','揾英雄泪'),59:('泻水置平地','吞声踯躅不敢言'),60:('古者富贵而名摩灭','难为俗人言也')}
MANUAL={1:'''君子曰：学不可以已。
青，取之于蓝，而青于蓝；冰，水为之，而寒于水。木直中绳，𫐓以为轮，其曲中规。虽有槁暴，不复挺者，𫐓使之然也。故木受绳则直，金就砺则利，君子博学而日参省乎己，则知明而行无过矣。
吾尝终日而思矣，不如须臾之所学也；吾尝跂而望矣，不如登高之博见也。登高而招，臂非加长也，而见者远；顺风而呼，声非加疾也，而闻者彰。假舆马者，非利足也，而致千里；假舟楫者，非能水也，而绝江河。君子生非异也，善假于物也。
积土成山，风雨兴焉；积水成渊，蛟龙生焉；积善成德，而神明自得，圣心备焉。故不积跬步，无以至千里；不积小流，无以成江海。骐骥一跃，不能十步；驽马十驾，功在不舍。锲而舍之，朽木不折；锲而不舍，金石可镂。蚓无爪牙之利，筋骨之强，上食埃土，下饮黄泉，用心一也。蟹六跪而二螯，非蛇鳝之穴无可寄托者，用心躁也。''',21:'''子曰：“君子食无求饱，居无求安，敏于事而慎于言，就有道而正焉，可谓好学也已。”
子曰：“人而不仁，如礼何？人而不仁，如乐何？”
子曰：“朝闻道，夕死可矣。”
子曰：“君子喻于义，小人喻于利。”
子曰：“见贤思齐焉，见不贤而内自省也。”
子曰：“质胜文则野，文胜质则史。文质彬彬，然后君子。”
曾子曰：“士不可以不弘毅，任重而道远。仁以为己任，不亦重乎？死而后已，不亦远乎？”
子曰：“譬如为山，未成一篑，止，吾止也。譬如平地，虽覆一篑，进，吾往也。”
子曰：“知者不惑，仁者不忧，勇者不惧。”
颜渊问仁。子曰：“克己复礼为仁。一日克己复礼，天下归仁焉。为仁由己，而由人乎哉？”颜渊曰：“请问其目。”子曰：“非礼勿视，非礼勿听，非礼勿言，非礼勿动。”颜渊曰：“回虽不敏，请事斯语矣。”
子贡问曰：“有一言而可以终身行之者乎？”子曰：“其恕乎！己所不欲，勿施于人。”
子曰：“小子何莫学夫《诗》？《诗》可以兴，可以观，可以群，可以怨。迩之事父，远之事君。多识于鸟兽草木之名。”'''}
def clean(number):
 s=BeautifulSoup((ROOT/f'reference/{number:02d}.html').read_text(encoding='utf-8'),'html.parser')
 body=max(s.select('.mw-parser-output'),key=lambda x:len(x.get_text()))
 for x in body.select('#headerContainer,table.ws-header,style,script,.licenseContainer,.catlinks,.ws-noexport,.noprint,.mw-editsection,.reference,.references,.mw-references-wrap,.noteTA,.variant-tooltip,.mw-heading,.toc'):x.decompose()
 text=cc.convert(body.get_text('',strip=True)).replace('馀','余').replace('䜩','宴').replace('借寇兵','藉寇兵')
 text=re.sub(r'〈[^〉]*〉','',text)
 return text
def norm(s):return ''.join(c for c in s if '\u3400'<=c<='\u9fff' or ord(c)>0x20000)
def crop(text,start,end):
 # Match anchors independently of punctuation, retaining source punctuation in the selected excerpt.
 positions=[i for i,c in enumerate(text) if norm(c)]
 plain=norm(text);a=plain.index(norm(start));b=plain.index(norm(end),a)+len(norm(end))
 lo=positions[a];hi=positions[b-1]+1
 while hi<len(text) and text[hi] in '。！？；！？””\"':hi+=1
 return text[lo:hi]
MANUAL[30]='昔闻洞庭水，今上岳阳楼。吴楚东南坼，乾坤日夜浮。亲朋无一字，老病有孤舟。戎马关山北，凭轩涕泗流。'
items=[]
for row in sorted([r for r in bank['recitations'] if r['userNumbers']],key=lambda r:min(r['userNumbers'])):
 n=min(row['userNumbers']);text=MANUAL.get(n)
 if text is None:
  raw=clean(n)
  # Only the final paragraph of Mengzi concerns the selected lesson.
  if n==23:raw=raw[raw.index('孟子曰：“人皆有不忍人之心'):]
  if n==13:
   # Include the final full sentence rather than stopping at its opening clause.
   BOUNDS[n]=('臣闻求木之长者','亏无为之大道哉')
  if n==36:BOUNDS[n]=('水经','而笑李渤之陋也')
  if n==35:BOUNDS[n]=('郭橐驼','传其事以为官戒')
  if n==56:BOUNDS[n]=('十年生死两茫茫','短松冈')
  if n==29:BOUNDS[n]=('舍南舍北皆春水','隔篱呼取尽余杯')
  if n==23:BOUNDS[n]=('孟子曰','不足以事父母')
  try:text=crop(raw,*BOUNDS[n])
  except ValueError:raise ValueError(f'Anchor not found for {n}: {BOUNDS[n]}; source end={raw[-220:]}')
  if n==44:text=re.sub(r'项脊生曰.*?余既为此志','余既为此志',text)
  if n==36:text='《'+text
  if n==18:text=text.replace('谈笑处','谈笑间').replace('人间如梦','人生如梦')
  if n==7:text=text.replace('明明如月','明明如月').replace('何时可掇','何时可掇')
  if n==8:text=text.replace('一去三十年','一去三十年')
 text=re.sub(r'\s+','',text)
 text=text.replace('茍','苟').replace('缾','瓶').replace('雕阑','雕栏').replace('慢撚','慢捻')
 if n==3:text=text.replace('所共食','所共适')
 item={k:row[k] for k in ['id','title','author','userNumbers','userRanges','rangeNote','location']}
 item.update(text=text,source=sources[n]['url'],sourceNote='公版古籍参考，已转换简体并按指定范围截取；异文须按手头课本核对。',rangeUnspecified=n==32)
 if n==1:item['sourceNote']='按常见教材《劝学》四段整理，公版古籍来源用于核对。'
 if n==21:item['sourceNote']='按统编教材所选十二章整理；引用的古文原作属于公版。'
 if n==32:item['sourceNote']+=' 原名单只有“重点段落”，此处提供从“武字子卿”至“须发尽白”的参考，必须自行指定本次起止。'
 items.append(item)
 assert len(norm(text))>=20,(n,text)
 print(n,item['title'],len(norm(text)),text[:16],text[-18:])
assert len(items)==58
assert sorted(n for i in items for n in i['userNumbers'])==list(range(1,61))
chars=set(''.join(i['text'] for i in items))|{chr(c) for c in range(0x4e00,0xa000)};sounds={}
for c in chars:
 if not norm(c):continue
 values=pinyin(c,style=Style.NORMAL,heteronym=True,errors=lambda s:[s])[0]
 sounds[c]=[v for v in values if re.fullmatch('[a-zv]+',v)]
output={'version':1,'name':'重庆高中语文背诵检查','notice':'用户原60条合并为58篇，保留原编号及原范围；本清单不声明为重庆统一考试范围。请按老师和手头课本确认参考文字。','items':items,'rows':bank['userRecitationList'],'sounds':sounds}
(ROOT/'assets/bank.json').write_text(json.dumps(output,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
