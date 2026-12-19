/** Lecture à voix haute (synthèse vocale du navigateur). */
export function speak(texts: string | string[], lang = "fr-FR") {
  const synth = window.speechSynthesis;
  if (!synth) return;
  synth.cancel();
  const voice = synth.getVoices().find((v) => v.lang.toLowerCase().startsWith(lang.slice(0, 2).toLowerCase()));
  for (const t of Array.isArray(texts) ? texts : [texts]) {
    const u = new SpeechSynthesisUtterance(t);
    u.lang = lang;
    if (voice) u.voice = voice;
    u.rate = lang.startsWith("ar") ? 0.9 : 1;
    synth.speak(u);
  }
}
/** Darija : lue avec une voix arabe (ar-MA si le navigateur l'a, sinon arabe standard). */
export const speakDarija = (texts: string | string[]) => speak(texts, "ar-MA");
export const hasArabicVoice = () => !!window.speechSynthesis?.getVoices().some((v) => v.lang.toLowerCase().startsWith("ar"));
export const stopSpeaking = () => window.speechSynthesis?.cancel();
