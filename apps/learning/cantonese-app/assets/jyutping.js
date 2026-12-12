"use strict";

// Examples show a full syllable, including its tone. A blank character marks a sound example.
const jyutpingInitials = [
  ["双唇和唇齿", [
    ["b", "巴", "baa1"], ["p", "怕", "paa3"], ["m", "媽", "maa1"], ["f", "花", "faa1"]
  ]],
  ["舌尖", [
    ["d", "打", "daa2"], ["t", "他", "taa1"], ["n", "那", "naa5"], ["l", "啦", "laa1"],
    ["z", "渣", "zaa1"], ["c", "叉", "caa1"], ["s", "沙", "saa1"]
  ]],
  ["舌根和喉部", [
    ["g", "家", "gaa1"], ["k", "卡", "kaa1"], ["ng", "牙", "ngaa4"],
    ["h", "蝦", "haa1"], ["gw", "瓜", "gwaa1"], ["kw", "誇", "kwaa1"]
  ]],
  ["滑音和零声母", [
    ["w", "蛙", "waa1"], ["j", "也", "jaa5"], ["零声母", "呀", "aa1"]
  ]]
];

const jyutpingFinals = [
  ["长 aa 和短 a", [
    ["aa", "渣", "zaa1"], ["aai", "齋", "zaai1"], ["aau", "嘲", "zaau1"],
    ["aam", "站", "zaam6"], ["aan", "山", "saan1"], ["aang", "掙", "zaang1"],
    ["aap", "集", "zaap6"], ["aat", "八", "baat3"], ["aak", "責", "zaak3"],
    ["a", "嘞", "la3"], ["ai", "擠", "zai1"], ["au", "周", "zau1"],
    ["am", "斟", "zam1"], ["an", "新", "san1"], ["ang", "增", "zang1"],
    ["ap", "十", "sap6"], ["at", "侄", "zat6"], ["ak", "則", "zak1"]
  ]],
  ["i 和 e", [
    ["i", "思", "si1"], ["iu", "消", "siu1"], ["im", "閃", "sim2"],
    ["in", "先", "sin1"], ["ing", "升", "sing1"], ["ip", "攝", "sip3"],
    ["it", "洩", "sit3"], ["ik", "識", "sik1"],
    ["e", "些", "se1"], ["ei", "四", "sei3"], ["eu", "掉", "deu6"],
    ["em", "𦧷", "lem2"], ["en", "", "jen1"], ["eng", "鄭", "zeng6"],
    ["ep", "夾", "gep6"], ["et", "坺", "pet6"], ["ek", "石", "sek6"]
  ]],
  ["o 和 u", [
    ["o", "可", "ho2"], ["oi", "開", "hoi1"], ["ou", "好", "hou2"],
    ["on", "看", "hon3"], ["ong", "康", "hong1"], ["ot", "喝", "hot3"],
    ["ok", "學", "hok6"], ["u", "夫", "fu1"], ["ui", "灰", "fui1"],
    ["un", "歡", "fun1"], ["ung", "風", "fung1"], ["ut", "闊", "fut3"], ["uk", "福", "fuk1"]
  ]],
  ["圆唇韵母 oe、eo、yu", [
    ["oe", "鋸", "goe3"], ["oeng", "疆", "goeng1"], ["oet", "", "oet1"],
    ["oek", "腳", "goek3"], ["eoi", "需", "seoi1"], ["eon", "詢", "seon1"],
    ["eot", "摔", "seot1"], ["yu", "書", "syu1"], ["yun", "孫", "syun1"],
    ["yut", "雪", "syut3"]
  ]],
  ["鼻音独立成音节", [
    ["m", "唔", "m4"], ["ng", "吳", "ng4"],
    ["um、up", "官方表列出，未给单字例", ""]
  ]]
];

const jyutpingLessons = [
  {
    id: "jyutping-start", title: "从零学粤拼", icon: "book",
    subtitle: "用三个部分读懂第一个粤语音节",
    tip: "粤拼用字母拼声音，用数字 1–6 标声调。「我」ngo5 可以拆成 ng、o 和 5。没有声母时，直接写韵母和声调。",
    sections: [
      ["拆开读", [
        ["ng + o + 5", "我", "ngo5"], ["n + ei + 5", "你", "nei5"],
        ["h + ou + 2", "好", "hou2"], ["aa + 1", "丫", "aa1"],
        ["m + 4", "唔", "m4"], ["ng + 4", "吳", "ng4"]
      ]]
    ],
    drill: "完整粤拼",
    practice: [
      ["我", "ngo5", "ng + o + 5"], ["你", "nei5", "n + ei + 5"],
      ["好", "hou2", "h + ou + 2"], ["丫", "aa1", "零声母 + aa + 1"],
      ["唔", "m4", "鼻音 m 自成音节"], ["吳", "ng4", "鼻音 ng 自成音节"]
    ]
  },
  {
    id: "jyutping-initials", title: "听清 19 个声母", icon: "sound",
    subtitle: "分辨送气、鼻音和容易混读的声母",
    tip: "用手掌感受 b/p、d/t、g/k、gw/kw、z/c 后的气流，后一个送气更明显。粤拼 j 像普通话拼音 y 的起头，官方表以「也」jaa5 为例；「一」jat1 也可用来练 j。",
    sections: [...jyutpingInitials, ["对比跟读", [
      ["n", "你", "nei5"], ["l", "李", "lei5"],
      ["ng", "我", "ngo5"], ["零声母", "我（口语变体）", "o5"]
    ]]],
    note: "本表已按香港语言学学会的声母表逐项校对：j 用「也」jaa5，n 用「那」naa5，l 用「啦」laa1；零声母不加字母，例如「呀」aa1。",
    note: "n 的气流从鼻腔出来，l 的气流从舌头两侧出来。先练 ngo5 的舌根鼻音，听到口语 o5 时也能认出来。",
    drill: "声母",
    practice: [
      ["巴", "baa1", "b"], ["怕", "paa3", "p"], ["你", "nei5", "n"],
      ["李", "lei5", "l"], ["我", "ngo5", "ng"], ["瓜", "gwaa1", "gw"],
      ["一", "jat1", "j"], ["丫", "aa1", "零声母"]
    ]
  },
  {
    id: "jyutping-finals", title: "听辨韵母和韵尾", icon: "sound",
    subtitle: "对比 aa / a、鼻音韵尾和短促的入声韵尾",
    tip: "韵母可以只含元音，也可以带韵尾。先比较「山」saan1 和「新」san1 的长短与口形，再练收尾。",
    sections: [
      ["先听这两组", [
        ["-m", "三", "saam1"], ["-n", "山", "saan1"], ["-ng", "生", "saang1"],
        ["-p", "十", "sap6"], ["-t", "八", "baat3"], ["-k", "識", "sik1"]
      ]], ...jyutpingFinals
    ],
    note: "收 -m 时闭唇，-n 用舌尖，-ng 用舌根。收 -p、-t、-k 时分别闭唇、用舌尖或舌根堵住气流，收住即可。a 和 oet 是 2018 年增补的韵母；um、up、en 在官方韵母表中列出但未给单字示例，所以页面明确标为音节示范，不冒充常用词。",
    drill: "韵母",
    practice: [
      ["山", "saan1", "aan"], ["新", "san1", "an"], ["三", "saam1", "aam"],
      ["生", "saang1", "aang"], ["十", "sap6", "ap"], ["八", "baat3", "aat"],
      ["識", "sik1", "ik"], ["書", "syu1", "yu"]
    ]
  },
  {
    id: "jyutping-blend", title: "拼读和听写", icon: "wave",
    subtitle: "把声、韵、调合起来，读出第一组日常词",
    tip: "先照着粤拼慢读，再点播核对。拼读时把声母、韵母连成一个音节，数字提示音高或升降。",
    sections: [["从单字读到词语", [
      ["ng + o + 5", "我", "ngo5"], ["n + ei + 5", "你", "nei5"],
      ["h + ou + 2", "好", "hou2"], ["n + ei + 5 · h + ou + 2", "你好", "nei5 hou2"],
      ["m + 4 · g + oi + 1", "唔該", "m4 goi1"], ["z + ou + 2 · s + an + 4", "早晨", "zou2 san4"]
    ]]],
    drill: "完整粤拼",
    practice: [
      ["我", "ngo5", "ng + o + 5"], ["你好", "nei5 hou2", "你 + 好"],
      ["唔該", "m4 goi1", "劳驾 / 谢谢"], ["早晨", "zou2 san4", "早上好"],
      ["一", "jat1", "舌尖收 -t"], ["食", "sik6", "舌根收 -k"]
    ],
    listening: true
  }
].map(({practice, drill, listening, ...entry}) => ({
  ...entry, stageIndex: 0,
  cards: practice.map(([text, ping, answerOrNote], index) => ({
    id: `${entry.id}-${index + 1}`, text, ping,
    meaning: answerOrNote,
    spelling: {part: drill, answer: drill === "完整粤拼" ? ping : answerOrNote, listening}
  }))
}));

const starter = stages[0].lessons;
const toneLesson = starter.find(item => item.id === "1-2");
const [jyutpingStart, jyutpingOnsets, jyutpingRhymes, jyutpingBlend] = jyutpingLessons;
stages[0].lessons = [jyutpingStart, jyutpingOnsets, jyutpingRhymes, toneLesson, jyutpingBlend,
  ...starter.filter(item => item !== toneLesson)];
lessons.splice(0, lessons.length, ...stages.flatMap(stage => stage.lessons));
for (const {cards} of jyutpingLessons) {
  for (const card of cards) cardsById.set(card.id, card);
}
