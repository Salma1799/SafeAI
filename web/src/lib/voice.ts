/** Lecture à voix haute (synthèse vocale du navigateur, en français). */
export function speak(texts: string | string[], lang = "fr-FR") {
  const synth = window.speechSynthesis;
  if (!synth) return;
  synth.cancel();
  for (const t of Array.isArray(texts) ? texts : [texts]) {
    const u = new SpeechSynthesisUtterance(t);
    u.lang = lang;
    u.rate = 0.95;
    synth.speak(u);
  }
}
export const stopSpeaking = () => window.speechSynthesis?.cancel();
