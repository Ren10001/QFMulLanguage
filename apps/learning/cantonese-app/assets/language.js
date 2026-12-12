"use strict";

const hanPattern = /\p{Script=Han}/u;
const checkedPhrases = new Map([...cardsById.values(), ...songs.flatMap(song => song.lines), ...toneMnemonics]
  .filter(card => !card.spelling)
  .map(card => [readingKey(card.text), card]));
let readingDictionary;

function readingKey(text) {
  return text.trim().replace(/[，。？！、,.!?]+$/u, "");
}

function courseAnnotation(text, ping) {
  const readings = ping.trim().split(/\s+/);
  let index = 0;
  return Array.from(text, character => {
    const han = hanPattern.test(character);
    const reading = han ? readings[index++] : undefined;
    return {character, reading, candidates: reading ? [reading] : [], unknown: han && !reading};
  });
}

function cantoneseAnnotation(text, checked = checkedPhrases.get(readingKey(text))?.ping) {
  readingDictionary ||= ToJyutping.customize(window.YueCourseReadings);
  const pairs = readingDictionary.getJyutpingCandidates(text);
  const syllables = checked?.trim().split(/\s+/);
  const useChecked = syllables?.length === pairs.filter(([character]) => hanPattern.test(character)).length;
  let index = 0;
  return pairs.map(([character, candidates]) => {
    const han = hanPattern.test(character);
    const reading = useChecked && han ? syllables[index++] : candidates[0];
    return {character, reading, candidates, unknown: han && !reading};
  });
}

// Colloquial pairs are ordered by preference where a source has multiple equivalents.
const everydayPairs = [
  ["你好", "你好"], ["早上好", "早晨"], ["晚上好", "晚上好"], ["晚安", "早唞"],
  ["明天见", "聽日見"], ["很高兴认识你", "好開心識到你"], ["你好吗", "你點呀"],
  ["你叫什么名字", "你叫咩名"], ["你吃饭了吗", "你食咗飯未"], ["吃饭了吗", "食咗飯未"],
  ["我已经吃饭了", "我食咗飯喇"], ["我还没吃饭", "我仲未食飯"], ["我还没吃", "我仲未食"],
  ["你在做什么", "你做緊乜嘢"], ["你在干什么", "你做緊乜嘢"], ["我在吃饭", "我食緊飯"],
  ["在做什么", "做緊乜嘢"], ["在家", "喺屋企"], ["在这里", "喺呢度"], ["在那里", "喺嗰度"],
  ["正在看", "睇緊"], ["正在吃", "食緊"], ["正在说", "講緊"], ["正在等", "等緊"], ["正在做", "做緊"],
  ["我想学粤语", "我想學廣東話"], ["我会说粤语", "我識講廣東話"],
  ["我不会说粤语", "我唔識講廣東話"], ["我听不懂", "我聽唔明"], ["我看不懂", "我睇唔明"],
  ["你会说普通话吗", "你識唔識講普通話"], ["你会说粤语吗", "你識唔識講廣東話"],
  ["请说慢一点", "唔該講慢啲"], ["请再说一遍", "唔該再講一次"], ["请问", "唔該我想問"],
  ["请稍等", "唔該等陣"], ["麻烦你", "唔該你"], ["劳驾", "唔該"], ["谢谢你", "多謝你"],
  ["谢谢", "多謝"], ["对不起", "對唔住"], ["没关系", "唔緊要"], ["不用客气", "唔使客氣"],
  ["不用谢", "唔使客氣"], ["借过一下", "借借"], ["麻烦结账", "唔該埋單"], ["结账", "埋單"],
  ["能帮我一下吗", "可唔可以幫下我"], ["需要帮忙吗", "使唔使幫手"], ["帮忙", "幫手"],
  ["你要去哪里", "你要去邊度"], ["你在哪里", "你喺邊度"], ["我在家", "我喺屋企"],
  ["在哪里", "喺邊度"], ["从哪里来", "由邊度嚟"], ["去哪儿", "去邊度"],
  ["现在几点了", "而家幾點"], ["几点见", "幾點見"], ["什么时候见", "幾時見"],
  ["有空吗", "得唔得閒"], ["你有空吗", "你得唔得閒"], ["我没空", "我唔得閒"], ["有空", "得閒"],
  ["我们一起去吃饭吧", "我哋一齊去食飯啦"], ["一起吃饭", "一齊食飯"], ["一起去", "一齊去"],
  ["明天我想去买东西", "聽日我想去買嘢"], ["买东西", "買嘢"], ["卖东西", "賣嘢"],
  ["多少钱", "幾多錢"], ["这个多少钱", "呢個幾多錢"], ["太贵了", "太貴喇"],
  ["便宜一点", "平啲"], ["便宜", "平"], ["可以便宜一点吗", "可唔可以平啲"],
  ["等一下", "等陣"], ["稍等一下", "等一等"], ["一会儿", "一陣"], ["待会儿", "一陣間"],
  ["怎么走", "點行"], ["地铁站", "地鐵站"], ["公交车", "巴士"], ["出租车", "的士"],
  ["坐车", "搭車"], ["下车", "落車"], ["换乘", "轉車"], ["左转", "轉左"], ["右转", "轉右"],
  ["穿过马路", "過馬路"], ["旁边", "隔籬"], ["回家", "返屋企"], ["回去", "返去"], ["回来", "返嚟"],
  ["昨天", "琴日"], ["今天", "今日"], ["明天", "聽日"], ["前天", "前日"], ["后天", "後日"],
  ["现在", "而家"], ["刚才", "頭先"], ["刚刚", "啱啱"], ["马上", "即刻"], ["很久", "好耐"],
  ["今晚", "今晚"], ["早上", "朝早"], ["中午", "晏晝"], ["下午", "下晝"], ["晚上", "夜晚"],
  ["这里", "呢度"], ["这儿", "呢度"], ["那里", "嗰度"], ["那儿", "嗰度"], ["哪里", "邊度"],
  ["哪儿", "邊度"], ["哪个", "邊個"], ["哪些", "邊啲"], ["这个", "呢個"], ["那个", "嗰個"],
  ["这些", "呢啲"], ["那些", "嗰啲"], ["这么", "咁"], ["那么", "咁"], ["这样", "咁樣"],
  ["怎么样", "點樣"], ["怎么", "點"], ["为什么", "點解"], ["什么", "乜嘢"], ["谁", "邊個"],
  ["多少", "幾多"], ["什么时候", "幾時"], ["一点儿", "少少"], ["一点点", "少少"],
  ["慢一点", "慢啲"], ["快一点", "快啲"], ["更多", "多啲"], ["一些", "一啲"], ["一起", "一齊"],
  ["我们", "我哋"], ["你们", "你哋"], ["他们", "佢哋"], ["她们", "佢哋"], ["他", "佢"], ["她", "佢"],
  ["我的", "我嘅"], ["你的", "你嘅"], ["他的", "佢嘅"], ["我们的", "我哋嘅"],
  ["粤语", "廣東話"], ["普通话", "普通話"], ["东西", "嘢"], ["吃饭", "食飯"], ["吃", "食"],
  ["喝茶", "飲茶"], ["喝水", "飲水"], ["喝", "飲"], ["带伞", "帶遮"], ["下雨", "落雨"],
  ["走路", "行路"], ["上班", "返工"], ["下班", "收工"], ["上学", "返學"], ["睡觉", "瞓覺"],
  ["起床", "起身"], ["洗澡", "沖涼"], ["房间", "房"], ["家里", "屋企"], ["孩子", "細路"],
  ["手机", "手機"], ["电脑", "電腦"], ["看电视", "睇電視"], ["看电影", "睇戲"], ["看书", "睇書"],
  ["看见", "睇見"], ["看", "睇"], ["说话", "講嘢"], ["聊天", "傾偈"], ["说", "講"],
  ["喜欢", "鍾意"], ["高兴", "開心"], ["难过", "唔開心"], ["没问题", "冇問題"],
  ["知道", "知"], ["不知道", "唔知"], ["不认识", "唔識"], ["明白", "明"], ["不懂", "唔明"],
  ["是不是", "係唔係"], ["不是", "唔係"], ["有没有", "有冇"], ["没有", "冇"], ["还有", "仲有"],
  ["能不能", "可唔可以"], ["要不要", "要唔要"], ["想不想", "想唔想"], ["不用", "唔使"],
  ["不可以", "唔可以"], ["不想", "唔想"], ["不会", "唔會"], ["不要", "唔好"], ["不", "唔"],
  ["真的", "真係"], ["已经", "已經"], ["还没", "仲未"], ["还是", "定係"], ["不过", "不過"],
  ["但是", "但係"], ["是", "係"], ["的", "嘅"],
  ["然后", "跟住"], ["幸好", "好彩"], ["最后", "到最後"], ["原来", "原來"], ["打算", "諗住"],
  ["想一想", "諗一諗"], ["我觉得", "我覺得"], ["有点", "有啲"], ["很好", "好好"], ["很", "好"],
  ["来了", "嚟咗"], ["走了", "走咗"], ["买了", "買咗"], ["吃了", "食咗"], ["看了", "睇咗"],
  ["了吧", "喇掛"], ["吧", "啦"], ["吗", "呀"]
];

const cantoneseOnly = [
  ["廣州話", "粤语"], ["粵語", "粤语"], ["點解呀", "为什么呀"], ["做緊嘢", "正在做事"],
  ["點算", "怎么办"], ["乜", "什么"], ["咩", "什么"], ["嚟", "来"], ["嗰陣", "那时候"],
  ["噉", "这样"], ["好犀利", "很厉害"], ["攰", "累"], ["唔該晒", "太麻烦你了"], ["多謝晒", "非常感谢"],
  ["冇乜", "没什么"], ["咗", "了"], ["嘅", "的"], ["係", "是"],
  ["喺", "在"], ["啲", "些"], ["喇", "了"], ["喎", "哦"], ["㗎", "的"]
];
const commonPhrases = [
  "我", "你", "都", "也", "又", "有", "想", "要", "去", "同", "和", "真", "会", "到", "可以",
  "香港", "广州", "朋友", "同学", "老师", "学校", "工作", "学习", "时间", "天气", "一个",
  "今天", "再见", "好", "大", "小", "多", "少", "先", "就", "啦", "呀", "啊", "呢",
  "等", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "百", "千", "万"
];

let offlineTranslator;

function translateOffline(text, toCantonese) {
  if (!offlineTranslator) {
    const toHK = OpenCC.Converter({from: "cn", to: "hk"});
    const toCN = OpenCC.Converter({from: "hk", to: "cn"});
    const toCanonical = value => toHK(toCN(value));
    const terminal = /[，。？！、,.!?]+$/u;
    const pairs = [...everydayPairs];
    for (const card of cardsById.values()) {
      const mandarin = card.meaning.replace(/（[^）]*）/gu, "").replace(terminal, "");
      if (!card.tone && /^[\p{Script=Han}]+$/u.test(mandarin)) {
        pairs.push([mandarin, card.text.replace(terminal, "")]);
      }
    }
    const forward = new Map();
    const backward = new Map();
    const add = (map, source, target) => {
      const key = toCanonical(source);
      if (!map.has(key)) map.set(key, target);
    };
    for (const [yue, cn] of cantoneseOnly) add(backward, yue, toCN(cn));
    for (const [cn, yue] of pairs) {
      add(forward, cn, yue);
      add(backward, yue, toCN(cn));
    }
    for (const text of commonPhrases) {
      add(forward, text, toHK(text));
      add(backward, text, toCN(text));
    }
    offlineTranslator = {forward, backward, toHK, toCN, toCanonical};
  }

  const {forward, backward, toHK, toCN, toCanonical} = offlineTranslator;
  const dictionary = toCantonese ? forward : backward;
  const convert = toCantonese ? toHK : toCN;
  const limit = Math.max(...[...dictionary.keys()].map(key => Array.from(key).length));
  const pieces = [];
  const append = (value, uncertain = false) => {
    const previous = pieces[pieces.length - 1];
    if (previous?.uncertain === uncertain) previous.text += value;
    else pieces.push({text: value, uncertain});
  };
  for (const segment of text.match(/\p{Script=Han}+|[^\p{Script=Han}]+/gu) || []) {
    if (!hanPattern.test(segment)) {
      append(segment);
      continue;
    }
    const original = Array.from(segment);
    const canonical = Array.from(toCanonical(segment));
    const characters = original.length === canonical.length ? original : canonical;
    for (let start = 0; start < canonical.length;) {
      let end = Math.min(start + limit, canonical.length);
      let found;
      while (end > start && found === undefined) {
        found = dictionary.get(canonical.slice(start, end).join(""));
        if (found === undefined) end--;
      }
      if (found !== undefined) {
        append(found);
        start = end;
      } else {
        append(convert(characters[start]), true);
        start++;
      }
    }
  }
  return pieces;
}
