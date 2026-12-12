"use strict";

// Each card has Cantonese, Jyutping, a Mandarin gloss, and optional exercise data.
const stages = [
  {
    title: "初级", en: "STARTER", name: "开口第一步", theme: "mint",
    description: "从打招呼到买东西，先把最常用的话说出口。",
    lessons: [
      ["初次见面", "打招呼、自我介绍和道别", "wave", "粤语日常问候常用「你好」「早晨」。道别时也常说「拜拜」。", [
        ["你好", "nei5 hou2", "你好"],
        ["早晨", "zou2 san4", "早上好", {listen: true}],
        ["你叫咩名？", "nei5 giu3 me1 meng2", "你叫什么名字？", {parts: ["你", "叫", "咩名"]}],
        ["我叫阿晴", "ngo5 giu3 aa3 cing4", "我叫阿晴", {scene: "对方问「你叫咩名？」。怎么介绍自己？"}],
        ["聽日見", "ting1 jat6 gin3", "明天见", {listen: true}]
      ]],
      ["认识九声六调", "读懂 1–6，分辨阴入、中入和阳入", "sound", "粤语传统上分九声，粤拼用 1–6 标调。先跟读这组 fu，比较六种音高和走向，再听三个收尾短促的入声例字。", [
        ["夫", "fu1", "第 1 声 · 阴平（高平）", {tone: 1}],
        ["虎", "fu2", "第 2 声 · 阴上（高升）", {tone: 2}],
        ["副", "fu3", "第 3 声 · 阴去（中平）", {tone: 3}],
        ["扶", "fu4", "第 4 声 · 阳平（低降）", {tone: 4}],
        ["婦", "fu5", "第 5 声 · 阳上（低升）", {tone: 5}],
        ["父", "fu6", "第 6 声 · 阳去（低平）", {tone: 6}]
      ]],
      ["礼貌用语", "道谢、道歉和请人帮忙", "heart", "收到礼物或赞赏时常说「多謝」。请人帮忙、得到服务或借过时常说「唔該」。", [
        ["唔該", "m4 goi1", "劳驾；谢谢你帮忙", {scene: "你想请人让一下路，先说什么？"}],
        ["多謝", "do1 ze6", "谢谢（收到礼物时）", {scene: "朋友送你一份礼物，你怎么道谢？"}],
        ["對唔住", "deoi3 m4 zyu6", "对不起", {listen: true}],
        ["唔緊要", "m4 gan2 jiu3", "没关系", {listen: true}],
        ["唔該借借", "m4 goi1 ze3 ze3", "麻烦借过一下", {parts: ["唔該", "借借"]}]
      ]],
      ["饮茶点单", "点喝的、选口味和结账", "cup", "「要」可用来点餐。「走冰」表示去掉冰块。「埋單」是结账。", [
        ["我要一杯奶茶", "ngo5 jiu3 jat1 bui1 naai5 caa4", "我要一杯奶茶", {parts: ["我", "要", "一杯", "奶茶"]}],
        ["一碟燒賣", "jat1 dip6 siu1 maai2", "一碟烧卖", {listen: true}],
        ["走冰", "zau2 bing1", "去冰"],
        ["有冇熱茶？", "jau5 mou5 jit6 caa4", "有没有热茶？", {parts: ["有冇", "熱茶"]}],
        ["唔該埋單", "m4 goi1 maai4 daan1", "麻烦结账", {scene: "在茶餐厅吃完了，你怎么叫服务员结账？"}]
      ]],
      ["数字与买东西", "问价、听懂价格、挑颜色", "bag", "「幾多錢」是「多少钱」。「蚊」在口语里指货币的一元。「呢個」是这个。", [
        ["呢個幾多錢？", "ni1 go3 gei2 do1 cin2", "这个多少钱？", {parts: ["呢個", "幾多", "錢"]}],
        ["十蚊", "sap6 man1", "十块钱", {listen: true}],
        ["三十蚊", "saam1 sap6 man1", "三十块钱", {listen: true}],
        ["有冇平啲嘅？", "jau5 mou5 peng4 di1 ge3", "有没有便宜一点的？"],
        ["我要藍色嗰個", "ngo5 jiu3 laam4 sik1 go2 go3", "我要蓝色的那个", {scene: "店员问你要红色还是蓝色。你想要蓝色，怎么回答？"}]
      ]]
    ]
  },
  {
    title: "中级", en: "EXPLORER", name: "走进日常", theme: "sun",
    description: "问路、约朋友、处理小意外，练习完整的生活对话。",
    lessons: [
      ["出门问路", "问方向、认路口和找车站", "map", "问路可用「點行」。指路时，「轉左」是左转，「過馬路」是穿过马路。", [
        ["地鐵站點行？", "dei6 tit3 zaam6 dim2 haang4", "地铁站怎么走？", {parts: ["地鐵站", "點", "行"]}],
        ["一直行", "jat1 zik6 haang4", "一直走", {listen: true}],
        ["到路口轉左", "dou3 lou6 hau2 zyun2 zo2", "到路口左转", {listen: true}],
        ["過咗馬路就到", "gwo3 zo2 maa5 lou6 zau6 dou3", "过了马路就到了", {parts: ["過咗", "馬路", "就", "到"]}],
        ["喺便利店隔籬", "hai2 bin6 lei6 dim3 gaak3 lei4", "在便利店旁边"]
      ]],
      ["约个时间", "问时间、发邀请和改期", "clock", "「得閒」表示有空，「不如」常用来提出建议。「改日」表示改天。", [
        ["你今晚得唔得閒？", "nei5 gam1 maan5 dak1 m4 dak1 haan4", "你今晚有空吗？", {parts: ["你", "今晚", "得唔得閒"]}],
        ["七點半見", "cat1 dim2 bun3 gin3", "七点半见", {listen: true}],
        ["不如一齊食飯", "bat1 jyu4 jat1 cai4 sik6 faan6", "不如一起吃饭吧", {scene: "朋友有空，你想提议一起吃饭。怎么说？"}],
        ["我會遲少少", "ngo5 wui5 ci4 siu2 siu2", "我会晚到一点", {listen: true}],
        ["我哋改日再約啦", "ngo5 dei6 goi2 jat6 zoi3 joek3 laa1", "我们改天再约吧", {parts: ["我哋", "改日", "再約", "啦"]}]
      ]],
      ["交通出行", "搭车、换乘和提醒下车", "train", "「搭車」是乘车。「落車」是下车，「轉車」是换车。", [
        ["搭巴士去", "daap3 baa1 si2 heoi3", "坐巴士去"],
        ["下一個站落車", "haa6 jat1 go3 zaam6 lok6 ce1", "下一站下车", {listen: true}],
        ["使唔使轉車？", "sai2 m4 sai2 zyun2 ce1", "要不要换车？", {parts: ["使唔使", "轉車"]}],
        ["架車幾時到？", "gaa3 ce1 gei2 si4 dou3", "车什么时候到？", {listen: true}],
        ["唔該有落", "m4 goi1 jau5 lok6", "麻烦停车，有人下车", {scene: "搭小巴时想提醒司机前面有乘客下车。怎么说？"}]
      ]],
      ["讲讲昨天", "说过去的事和有过的经历", "book", "「咗」常标记动作已经完成，「過」常用来描述曾经有过的经历。", [
        ["我食咗飯喇", "ngo5 sik6 zo2 faan6 laa3", "我已经吃过饭了", {parts: ["我", "食咗", "飯", "喇"]}],
        ["你去過香港未？", "nei5 heoi3 gwo3 hoeng1 gong2 mei6", "你去过香港吗？", {listen: true}],
        ["我未試過", "ngo5 mei6 si3 gwo3", "我没试过"],
        ["琴日落咗雨", "kam4 jat6 lok6 zo2 jyu5", "昨天下雨了", {listen: true}],
        ["我啱啱返到屋企", "ngo5 ngaam1 ngaam1 faan1 dou3 uk1 kei2", "我刚到家", {parts: ["我", "啱啱", "返到", "屋企"]}]
      ]],
      ["开口求助", "说明问题并请对方重复", "heart", "「可唔可以」可用来提出请求。「唔見咗」表示东西不见了。", [
        ["可唔可以幫下我？", "ho2 m4 ho2 ji5 bong1 haa5 ngo5", "能帮我一下吗？", {parts: ["可唔可以", "幫下", "我"]}],
        ["我唔見咗部手機", "ngo5 m4 gin3 zo2 bou6 sau2 gei1", "我手机不见了", {listen: true}],
        ["麻煩你講多次", "maa4 faan4 nei5 gong2 do1 ci3", "麻烦你再说一次", {scene: "刚才没听清，你想请对方重复一遍。怎么说？"}],
        ["可唔可以講慢啲？", "ho2 m4 ho2 ji5 gong2 maan6 di1", "能说慢一点吗？", {listen: true}],
        ["我聽唔明", "ngo5 ting1 m4 ming4", "我听不懂"]
      ]]
    ]
  },
  {
    title: "高级", en: "FLUENT PRACTICE", name: "聊得更自然", theme: "lilac",
    description: "练习表达立场、委婉拒绝和口语语气，在对话中接得住话。",
    lessons: [
      ["表达意见", "说看法、提出不同意见和保留态度", "chat", "「我覺得」引出个人看法。「未必」表示事情不一定如此，语气比较委婉。", [
        ["我覺得幾合理", "ngo5 gok3 dak1 gei2 hap6 lei5", "我觉得挺合理的", {listen: true}],
        ["我又唔係咁睇", "ngo5 jau6 m4 hai6 gam2 tai2", "我倒不是这么看的", {scene: "你对同一件事有不同的看法，怎么引出自己的意见？"}],
        ["呢個方法未必得", "ni1 go3 fong1 faat3 mei6 bit1 dak1", "这个方法未必行得通", {parts: ["呢個", "方法", "未必", "得"]}],
        ["睇情況先啦", "tai2 cing4 fong3 sin1 laa1", "先看情况吧", {listen: true}],
        ["我明你嘅意思", "ngo5 ming4 nei5 ge3 ji3 si1", "我懂你的意思"]
      ]],
      ["说说原因", "用因果、转折和条件组织句子", "book", "「不過」用来转折，「就算……都……」可表示让步，「如果……就……」引出条件和结果。", [
        ["因為落雨，所以我冇去", "jan1 wai6 lok6 jyu5 so2 ji5 ngo5 mou5 heoi3", "因为下雨，所以我没去", {parts: ["因為", "落雨", "所以", "我", "冇去"]}],
        ["我想去，不過冇時間", "ngo5 soeng2 heoi3 bat1 gwo3 mou5 si4 gaan3", "我想去，不过没时间", {listen: true}],
        ["就算落雨，我都會去", "zau6 syun3 lok6 jyu5 ngo5 dou1 wui5 heoi3", "就算下雨，我也会去", {parts: ["就算", "落雨", "我", "都會去"]}],
        ["既然你得閒，不如一齊去", "gei3 jin4 nei5 dak1 haan4 bat1 jyu4 jat1 cai4 heoi3", "既然你有空，不如一起去", {listen: true}],
        ["如果有位，我就留俾你", "jyu4 gwo2 jau5 wai2 ngo5 zau6 lau4 bei2 nei5", "如果有位置，我就给你留着"]
      ]],
      ["语气变一变", "用句末语气词表达确认、惊讶和提醒", "sound", "「㗎」可加强确认或说明，「咩」常用于带惊讶或疑问的反问，「喎」可提示对方留意信息。实际语气也取决于声调和情境。", [
        ["真係㗎？", "zan1 hai6 gaa3", "真的啊？", {scene: "朋友说中了大奖，你想确认这件事是不是真的。怎么问？"}],
        ["你唔知咩？", "nei5 m4 zi1 me1", "你不知道吗？", {listen: true}],
        ["聽日放假喎", "ting1 jat6 fong3 gaa3 wo3", "明天放假哦", {parts: ["聽日", "放假", "喎"]}],
        ["我走先喇", "ngo5 zau2 sin1 laa3", "我先走啦", {listen: true}],
        ["好啊，一齊去吖", "hou2 aa3 jat1 cai4 heoi3 aa1", "好啊，一起去吧"]
      ]],
      ["委婉与协商", "婉拒、追问和提出调整", "chat", "「恐怕」加上具体情况可以委婉地回绝。「要唔要」既可以询问，也可以用来提出选项。", [
        ["今次恐怕唔得喇", "gam1 ci3 hung2 paa3 m4 dak1 laa3", "这次恐怕不行了", {scene: "你这次确实去不了，怎么委婉回绝？"}],
        ["可唔可以押後少少？", "ho2 m4 ho2 ji5 aat3 hau6 siu2 siu2", "能稍微推迟一点吗？", {parts: ["可唔可以", "押後", "少少"]}],
        ["等我諗諗先", "dang2 ngo5 nam2 nam2 sin1", "让我先想一想", {listen: true}],
        ["要唔要再傾下？", "jiu3 m4 jiu3 zoi3 king1 haa5", "要不要再聊聊？"],
        ["我盡量就你嘅時間", "ngo5 zeon6 loeng6 zau6 nei5 ge3 si4 gaan3", "我尽量配合你的时间", {listen: true}]
      ]],
      ["讲一个故事", "说事情的先后顺序和出乎意料的结果", "map", "用「本來」交代原计划，用「點知」带出意外，用「到最後」交代结果。", [
        ["我本來諗住行返去", "ngo5 bun2 loi4 nam2 zyu6 haang4 faan1 heoi3", "我本来打算走回去", {parts: ["我", "本來", "諗住", "行返去"]}],
        ["點知突然落大雨", "dim2 zi1 dat6 jin4 lok6 daai6 jyu5", "谁知突然下大雨", {listen: true}],
        ["好彩我帶咗遮", "hou2 coi2 ngo5 daai3 zo2 ze1", "幸好我带了伞", {scene: "突然下雨，你想说幸好有带伞。怎么说？"}],
        ["跟住我哋去咗食飯", "gan1 zyu6 ngo5 dei6 heoi3 zo2 sik6 faan6", "接着我们去吃饭了", {listen: true}],
        ["到最後都趕得切", "dou3 zeoi3 hau6 dou1 gon2 dak1 cit3", "最后还是赶上了", {parts: ["到最後", "都", "趕得切"]}]
      ], true]
    ]
  }
];

const lessons = stages.flatMap((stage, stageIndex) => {
  stage.lessons = stage.lessons.map(([title, subtitle, icon, tip, rows, free = false], index) => {
    const id = `${stageIndex + 1}-${index + 1}`;
    const cards = rows.map(([text, ping, meaning, exercise = {}], cardIndex) => ({
      id: `${id}-${cardIndex + 1}`, text, ping, meaning, ...exercise
    }));
    return {id, title, subtitle, icon, tip, cards, stageIndex, index, free};
  });
  stage.lessons.push({
    id: `${stageIndex + 1}-6`, title: "阶段挑战", subtitle: "用一轮混合练习检验本阶段所学", icon: "trophy",
    stageIndex, index: 5, challenge: true, free: true
  });
  return stage.lessons;
});
const cardsById = new Map(lessons.flatMap(lesson => (lesson.cards || []).map(card => [card.id, card])));

const toneGuide = {
  entering: [
    ["七", "cat1", "阴入 · 传统第 7 声，粤拼标 1"],
    ["八", "baat3", "中入 · 传统第 8 声，粤拼标 3"],
    ["十", "sap6", "阳入 · 传统第 9 声，粤拼标 6"],
  ],
  mnemonics: [
    ["三九四，零五二", "saam1 gau2 sei3 ling4 ng5 ji6", "1 → 2 → 3 → 4 → 5 → 6"],
    ["山水靚，人馬旺", "saan1 seoi2 leng3 jan4 maa5 wong6", "1 → 2 → 3 → 4 → 5 → 6"],
    ["風水變，財無望", "fung1 seoi2 bin3 coi4 mou4 mong6", "1 → 2 → 3 → 4 → 4 → 6。「無」读 mou4，换成「有」jau5 可练完整六调。"],
    ["邊鬼個，嚟買地", "bin1 gwai2 go3 lai4 maai5 dei6", "1 → 2 → 3 → 4 → 5 → 6"],
    ["呢碗正，牛腩麵", "ni1 wun2 zeng3 ngau4 naam5 min6", "1 → 2 → 3 → 4 → 5 → 6"],
  ],
};

const toneMnemonics = toneGuide.mnemonics.map(([text, ping], index) => ({
  id: `tone-mnemonic-${index + 1}`, text, ping
}));

const toneRecordingGroups = [
  {title: "番茄酱牛腩面一百碟", prefix: "m", phrase: "p-menu",
    note: "「茄」的单字原录音升调不明显。练阴上时可点听「史 si2」或「苦 fu2」。",
    text: "番茄酱牛腩面一百碟", ping: "faan1 ke2 zoeng3 ngau4 naam5 min6 jat1 baak3 dip6"},
  {title: "诗史试时市事色锡食", prefix: "s", phrase: "p-si",
    text: "诗史试时市事色锡食", ping: "si1 si2 si3 si4 si5 si6 sik1 sik3 sik6"},
  {title: "夫苦富扶妇父", prefix: "f", phrase: "p-fu",
    text: "夫苦富扶妇父", ping: "fu1 fu2 fu3 fu4 fu5 fu6"},
  {title: "数字口诀 394052786", prefix: "n",
    text: "三九四零五二七八六", ping: "saam1 gau2 sei3 ling4 ng5 ji6 cat1 baat3 luk6"}
].map(({prefix, phrase, ...group}) => {
  const syllables = group.ping.split(" ");
  return {
    ...group,
    phraseId: phrase ? `tone-recording-${phrase}` : null,
    examples: Array.from(group.text, (text, index) => ({
      id: `tone-recording-${prefix}${index + 1}`, text, ping: syllables[index], tone: index + 1
    }))
  };
});

const toneRecordings = new Map(toneRecordingGroups.flatMap(group => [
  ...group.examples.map(example => [example.id, example]),
  ...(group.phraseId ? [[group.phraseId, group]] : [])
]));

const songs = [
  {
    id: "song-1", title: "早晨去飲茶", level: "初级", theme: "mint", bpm: 104,
    description: "用一首轻快的小歌练问候、点单和道别。",
    lines: [
      ["你好呀，早晨", "nei5 hou2 aa3 zou2 san4", "你好呀，早上好。"],
      ["一齊去飲茶", "jat1 cai4 heoi3 jam2 caa4", "一起去喝茶。"],
      ["唔該一杯茶", "m4 goi1 jat1 bui1 caa4", "麻烦来一杯茶。"],
      ["多謝，聽日見", "do1 ze6 ting1 jat6 gin3", "谢谢，明天见。"]
    ]
  },
  {
    id: "song-2", title: "雨後一齊行", level: "中级", theme: "lilac", bpm: 90,
    description: "用「琴日」「好彩」「跟住」把经历连成一个小故事。",
    lines: [
      ["琴日落大雨", "kam4 jat6 lok6 daai6 jyu5", "昨天下大雨。"],
      ["好彩我帶遮", "hou2 coi2 ngo5 daai3 ze1", "幸好我带了伞。"],
      ["跟住一齊行", "gan1 zyu6 jat1 cai4 haang4", "接着一起走。"],
      ["行到屋企喇", "haang4 dou3 uk1 kei2 laa3", "走到家了。"]
    ]
  }
].map(song => ({
  ...song,
  lines: song.lines.map(([text, ping, meaning], index) => ({
    id: `${song.id}-read-${index + 1}`, sungId: `${song.id}-line-${index + 1}`, text, ping, meaning
  }))
}));

