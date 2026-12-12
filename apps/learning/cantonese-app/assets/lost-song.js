"use strict";

// The lyrics, readings and cue times come from the supplied lyrics.html.
const lostSong = {
  id: "lost-song",
  title: "迷失的歌",
  artist: "夏韶声",
  level: "港乐经典",
  theme: "lilac",
  description: "夏韶声演唱 · 离线视频与逐句粤拼对照。",
  video: "lost-song",
  duration: "01:00",
  aspect: "4 / 3",
  cues: [2.5, 10.0, 17.0, 25.0, 31.0, 40.0, 47.0, 53.5, 61.0, 68.5, 76.0, 83.5],
  lines: [
    { zh: "旁人來靜靜看我到底哀傷等甚麼",
      py: ["pong4","jan4","loi4","zing6","zing6","hon3","ngo5","dou3","dai2","oi1","soeng1","dang2","sam6","mo1"] },
    { zh: "旁人來回關心中安慰愛已沒結果",
      py: ["pong4","jan4","loi4","wui4","gwaan1","sam1","zung1","on1","wai3","oi3","ji5","mut6","git3","gwo2"] },
    { zh: "熱烈地開解一生等你也是奈何",
      py: ["jit6","lit6","dei6","hoi1","gaai2","jat1","sang1/saang1","dang2","nei5","jaa5","si6","noi6","ho4"] },
    { zh: "仿佛我在拚命要希罕援助",
      py: ["pong4/fong2","fat1","ngo5","zoi6","pun3","ming6/meng6","jiu3","hei1","hon2","wun4/jyun4","zo6"] },
    { zh: "旁人來靜靜探聽我昨天那裡出錯",
      py: ["pong4","jan4","loi4","zing6","zing6","taam3","ting1/teng1","ngo5","zok3/zok6","tin1","naa5","leoi5","ceot1","co3/cok3"] },
    { zh: "何時重逢迷失中飄起這首歌",
      py: ["ho4","si4","cung45/zung6","fung4","mai4","sat1","zung1","piu1","hei2","ze5","sau2","go1"] },
    { zh: "是舊日是認真執著的某個故事",
      py: ["si6","gau6","jat6","si6","jing6","zan1","zap1","zoek6","dik1","mau5","go3","gu3","si6"] },
    { zh: "可惜這份信念到今天多麼無助",
      py: ["ho2","sik1","ze5","fan6","seon3","nim6","dou3","gam1","tin1","do1","mo1","mou4","zo6"] },
    { zh: "曾天天真真的你 愛假想某日別離後",
      py: ["cang4","tin1","tin1","zan1","zan1","dik1","nei5","oi3","gaa2/gaa3","soeng2","mau5","jat6","bit6","lei4","hau6"] },
    { zh: "如孤孤單單的我 會否等你就似這歌",
      py: ["jyu4","gu1","gu1","daan1","daan1","dik1","ngo5","wui","fau2","dang2","nei5","zau6","ci5","ze5","go1"] },
    { zh: "而飄飄忽忽的你 到真的決定別離後",
      py: ["ji4","piu1","piu1","fat1","fat1","dik1","nei5","dou3","zan1","dik1","kyut3","ding6","bit6","lei4","hau6"] },
    { zh: "留低空空虛虛的我 估不到結局是這歌",
      py: ["lau4","dai1","hung1","hung1","heoi1","heoi1","dik1","ngo5","gu2","bat1","dou3","git3","guk6","si6","ze5","go1"] }
  ]
};

