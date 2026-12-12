"use strict";

// Keep the supplied text, readings, and chorus repetitions in video order.
const qianqianSong = {
  id: "song-featured",
  title: "千千阕歌",
  artist: "陈慧娴",
  level: "港乐经典",
  theme: "sun",
  description: "陈慧娴演唱 · 黑胶版视频与逐句粤拼对照。",
  video: "qianqian",
  duration: "04:57",
  aspect: "16 / 9",
  // Seconds measured at the first visible caption of each supplied lyric line.
  cues: [
    17.2, 24.4, 31.5, 38.4,
    45.6, 49.3, 52.4,
    59.0, 66.1, 73.7, 77.2, 80.8,
    120.3, 127.4, 134.4, 141.5,
    148.7, 151.9, 155.4,
    162.0, 169.2, 176.7, 180.2, 183.8,
    203.7, 208.6, 212.2,
    218.8, 226.0, 233.5, 237.0, 240.6,
    247.2, 254.4, 261.9, 269.1
  ],
  lines: [
    ["徐徐回望 曾属于彼此的晚上", "ceoi4 ceoi4 wui4 mong6 cang4 suk6 jyu1 bei2 ci2 dik1 maan5 soeng56"],
    ["红红仍是你 赠我的心中艳阳", "hung4 hung4 jing4 si6 nei5 zang6 ngo5 dik1 sam1 zung1 jim6 joeng4"],
    ["如流傻泪 祈望可体恤兼见谅", "jyu4 lau4 so4 leoi6 kei4 mong6 ho2 tai2 seot1 gim1 gin3 loeng6"],
    ["明晨离别你 路也许孤单得漫长", "ming4 san4 lei4 bit6 nei5 lou6 jaa5 heoi2 gu1 daan1 dak1 maan6 coeng4/zoeng2"],

    ["一瞬间 太多东西要讲", "jat1 seon3 gaan13 taai3 do1 dung1 sai1 jiu3 gong2"],
    ["可惜即将在各一方", "ho2 sik1 zik1 zoeng1 zoi6 gok3 jat1 fong1"],
    ["只好深深把这刻尽凝望", "zi2 hou2 sam1 sam1 baa2 ze5 hak1 zeon6 jing4 mong6"],

    ["来日纵使千千阕歌 飘于远方我路上", "loi4 jat6 zung3/zung1 si2 cin1 cin1 kyut1 go1 piu1 jyu1 jyun5 fong1 ngo5 lou6 soeng56"],
    ["来日纵使千千晚星 亮过今晚月亮", "loi4 jat6 zung3/zung1 si2 cin1 cin1 maan5 sing1 loeng6 gwo3 gam1 maan5 jyut6 loeng6"],
    ["都比不起这宵美丽", "dou1 bei2 bat1 hei2 ze5 siu1 mei5 lai6"],
    ["亦绝不可使我更欣赏", "jik6 zyut6 bat1 ho2 si2 ngo5 gang13 jan1 soeng2"],
    ["因你今晚共我唱", "jan1 nei5 gam1 maan5 gung6 ngo5 coeng3"],

    ["临行临别 才顿感哀伤的漂亮", "lam4 hang4/hang6/hong4 lam4 bit6 coi4 deon6 gam2 oi1 soeng1 dik1 piu1/piu3 loeng6"],
    ["原来全是你 令我的思忆漫长", "jyun4 loi4 cyun4 si6 nei5 ling6 ngo5 dik1 si1 jik1 maan6 coeng4/zoeng2"],
    ["何年何月 才又可今宵一样", "ho4 nin4 ho4 jyut6 coi4 jau6 ho2 gam1 siu1 jat1 joeng6"],
    ["停留凝望里 让眼睛讲彼此立场", "ting4 lau4 jing4 mong6 leoi5 joeng6 ngaan5 zing1 gong2 bei2 ci2 laap6 coeng4"],

    ["当某天 雨点轻敲你窗", "dong13 mau5 tin1 jyu5 dim2 hing1/heng1 haau1 nei5 coeng1"],
    ["当风声吹乱你构想", "dong13 fung1 sing1/seng1 ceoi1 lyun6 nei5 kau3/gau3 soeng2"],
    ["可否抽空想这张旧模样", "ho2 fau2 cau1 hung1 soeng2 ze5 zoeng1 gau6 mou4 joeng6"],

    ["来日纵使千千阕歌 飘于远方我路上", "loi4 jat6 zung3/zung1 si2 cin1 cin1 kyut1 go1 piu1 jyu1 jyun5 fong1 ngo5 lou6 soeng56"],
    ["来日纵使千千晚星 亮过今晚月亮", "loi4 jat6 zung3/zung1 si2 cin1 cin1 maan5 sing1 loeng6 gwo3 gam1 maan5 jyut6 loeng6"],
    ["都比不起这宵美丽", "dou1 bei2 bat1 hei2 ze5 siu1 mei5 lai6"],
    ["亦绝不可使我更欣赏", "jik6 zyut6 bat1 ho2 si2 ngo5 gang13 jan1 soeng2"],
    ["因你今晚共我唱", "jan1 nei5 gam1 maan5 gung6 ngo5 coeng3"],

    ["怎都比不起这宵美丽", "zam2 dou1 bei2 bat1 hei2 ze5 siu1 mei5 lai6"],
    ["亦绝不可使我更欣赏", "jik6 zyut6 bat1 ho2 si2 ngo5 gang13 jan1 soeng2"],
    ["因今宵的我可共你唱", "jan1 gam1 siu1 dik1 ngo5 ho2 gung6 nei5 coeng3"],

    ["来日纵使千千阕歌 飘于远方我路上", "loi4 jat6 zung3/zung1 si2 cin1 cin1 kyut1 go1 piu1 jyu1 jyun5 fong1 ngo5 lou6 soeng56"],
    ["来日纵使千千晚星 亮过今晚月亮", "loi4 jat6 zung3/zung1 si2 cin1 cin1 maan5 sing1 loeng6 gwo3 gam1 maan5 jyut6 loeng6"],
    ["都比不起这宵美丽", "dou1 bei2 bat1 hei2 ze5 siu1 mei5 lai6"],
    ["亦绝不可使我更欣赏", "jik6 zyut6 bat1 ho2 si2 ngo5 gang13 jan1 soeng2"],
    ["因你今晚共我唱", "jan1 nei5 gam1 maan5 gung6 ngo5 coeng3"],

    ["来日纵使千千阕歌 飘于远方我路上", "loi4 jat6 zung3/zung1 si2 cin1 cin1 kyut1 go1 piu1 jyu1 jyun5 fong1 ngo5 lou6 soeng56"],
    ["来日纵使千千晚星 亮过今晚月亮", "loi4 jat6 zung3/zung1 si2 cin1 cin1 maan5 sing1 loeng6 gwo3 gam1 maan5 jyut6 loeng6"],
    ["都比不起这宵美丽 都洗不清今晚我所想", "dou1 bei2 bat1 hei2 ze5 siu1 mei5 lai6 dou1 sai2 bat1 cing1 gam1 maan5 ngo5 so2 soeng2"],
    ["因不知哪天再共你唱", "jan1 bat1 zi1 naa5 tin1 zoi3 gung6 nei5 coeng3"]
  ].map(([zh, ping]) => ({zh, py: ping.split(" ")}))
};
