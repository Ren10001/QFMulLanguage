from pathlib import Path
import json,urllib.request,urllib.parse,concurrent.futures,time
ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'reference';CACHE.mkdir(exist_ok=True)
bank=json.loads((ROOT.parent/'android-app/diagnostic/curriculum.json').read_text(encoding='utf-8'))
PAGES={1:'荀子/勸學',2:'師說',3:'前赤壁賦',4:'登泰山記',5:'詩經/靜女',6:'涉江采芙蓉',7:'短歌行 (曹操)',8:'歸園田居',9:'夢遊天姥吟留別',10:'登高 (杜甫)',11:'論語/先進',12:'諫逐客書',13:'諫太宗十思疏',14:'答司馬諫議書',15:'阿房宮賦',16:'六國論 (蘇洵)',17:'琵琶行',18:'念奴嬌 (蘇軾)',19:'永遇樂 (辛棄疾)',20:'聲聲慢 (李清照)',21:'論語',22:'禮記/大學',23:'孟子/公孫丑上',24:'莊子/逍遙遊',25:'詩經/無衣',26:'春江花月夜 (張若虛)',27:'將進酒 (李白)',28:'蜀相',29:'客至',30:'登岳陽樓',31:'史記/卷084',32:'漢書/卷054',33:'過秦論',34:'五代史伶官傳序',35:'種樹郭橐駝傳',36:'石鐘山記',37:'燕歌行 (高適)',38:'李憑箜篌引',39:'菩薩蠻 (溫庭筠)',40:'錦瑟',41:'詩經/氓',42:'離騷',43:'陳情表',44:'項脊軒志',45:'蘭亭集序',46:'歸去來兮辭',47:'蜀道難 (李白)',49:'望海潮 (柳永)',50:'揚州慢 (姜夔)',51:'虞美人 (李煜)',52:'鵲橋仙 (秦觀)',53:'書憤',54:'臨安春雨初霽',55:'桂枝香 (王安石)',56:'江城子 (蘇軾)',57:'水龍吟 (辛棄疾)',59:'擬行路難',60:'報任少卿書'}
PAGES.update({1:'荀子/勸學篇',10:'登高',11:'論語/先進第十一',25:'詩經/無衣 (秦風)',43:'陳情表 (西晉)',46:'歸去來辭',50:'揚州慢',53:'書憤 (陸游)',55:'詞-桂枝香',56:'江城子 (蘇軾)/江城子 (乙卯正月二十日夜記夢)'})
def fetch(pair):
 number,page=pair;p=CACHE/f'{number:02d}.html';url='https://zh.wikisource.org/zh-hans/'+urllib.parse.quote(page,safe='/')
 if not p.exists() or number in {25,43,46,53,56}:
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RecitationStudyBuild/1.0 (public domain classical texts)'}),timeout=45) as r:p.write_bytes(r.read())
  except Exception as e:return {'number':number,'page':page,'url':url,'error':str(e)}
 return {'number':number,'page':page,'url':url,'bytes':p.stat().st_size}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,PAGES.items()))
(CACHE/'sources.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
for r in rows:print(r['number'],r.get('bytes',r.get('error')))
