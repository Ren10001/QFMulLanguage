"use strict";

const microsoftVoices = {
  msMale: {name: "zh-HK-WanLungNeural", suffix: "ms-male", fallback: "male"},
  msFemale: {name: "zh-HK-HiuMaanNeural", suffix: "ms-female", fallback: "female"}
};
const toneSequence = {text: "夫、虎、副、扶、婦、父", ping: "fu1 fu2 fu3 fu4 fu5 fu6"};
const enteringSequence = {text: "十、七、識", ping: "sap6 cat1 sik1"};
const microsoftClipIds = new Set(window.YueMicrosoftClips || []);

function isMicrosoftVoice(voice) {
  return Object.prototype.hasOwnProperty.call(microsoftVoices, voice);
}

function microsoftClipId(id, voice, speed) {
  return `${id}-${microsoftVoices[voice].suffix}-${speed}`;
}

function microsoftCourseVoiceAvailable(voice) {
  return microsoftClipIds.has(microsoftClipId("2-2-1", voice, "normal"));
}

function microsoftToneVoiceAvailable(voice) {
  return microsoftClipIds.has(microsoftClipId(toneRecordingGroups[0].phraseId, voice, "normal"));
}

function microsoftVoiceAvailable(voice) {
  return microsoftCourseVoiceAvailable(voice) || microsoftToneVoiceAvailable(voice);
}

function microsoftJyutpingId(ping) {
  return `jp-${ping.trim().split(/\s+/).join("-")}`;
}

function microsoftLearningCatalog() {
  const entries = new Map();
  const add = (id, text, ping) => { if (!entries.has(id)) entries.set(id, {id, text, ping}); };
  for (const card of [...cardsById.values(), ...songs.flatMap(song => song.lines)]) {
    if (!card.spelling) add(card.id, card.text, card.ping);
  }
  const examples = jyutpingLessons.flatMap(lesson => lesson.sections.flatMap(([, samples]) => samples));
  for (const [, text, ping] of examples) {
    if (ping) add(microsoftJyutpingId(ping), text.split("（")[0], ping);
  }
  for (const card of cardsById.values()) {
    if (card.spelling) add(microsoftJyutpingId(card.ping), card.text, card.ping);
  }
  for (const [group, samples] of Object.entries(toneGuide)) {
    samples.forEach(([text, ping], index) => add(`tone-${group}-${index}`, text, ping));
  }
  for (const {text, ping} of [toneSequence, enteringSequence]) add(microsoftJyutpingId(ping), text, ping);
  return Array.from(entries.values());
}
