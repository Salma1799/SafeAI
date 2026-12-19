import clsx from "clsx";
import { CheckCircle2, Copy, MessageCircle, Printer, Sparkles, Users, Volume2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Card, PageHeader, Skeleton } from "../components/ui";
import { api, type Briefing } from "../lib/api";
import { EQUIPE_LABEL } from "../lib/status";
import { useApp } from "../lib/store";
import { speak, speakDarija } from "../lib/voice";

type Script = "latin" | "arabe";

export default function BriefingPage() {
  const { siteId } = useApp();
  const [b, setB] = useState<Briefing | null>(null);
  const [team, setTeam] = useState("tous");
  const [script, setScript] = useState<Script>("latin");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const load = (llm = false) => api.briefing(siteId, llm).then(setB);
  useEffect(() => { setB(null); setTeam("tous"); load().catch(() => undefined); }, [siteId]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!b) return <Skeleton className="h-[70vh]" />;

  const eq = b.equipes.find((e) => e.id === team);
  const consignes = eq ? eq.consignes : b.consignes;
  const text = eq ? eq[script] : b[script];
  const sentFor = (id: string) => b.envoyes.some((e) => e.equipe === id);
  const mark = async (canal: string) => { await api.briefingSent(siteId, team, canal); await load(); };

  return (
    <div>
      <PageHeader title="Briefing du matin en Darija"
        subtitle={`${b.chantier} · ${b.mesures.length} consignes du plan du jour · une version par équipe, pour que chaque ouvrier comprenne`}
        actions={<>
          <button onClick={() => (script === "arabe" ? speakDarija(text.split("\n")) : speak(text.split("\n"), "ar-MA"))} className="btn-ghost"><Volume2 size={16} />Écouter</button>
          <a href={`https://wa.me/?text=${encodeURIComponent(text)}`} target="_blank" rel="noreferrer" onClick={() => mark("whatsapp")} className="btn-primary"><MessageCircle size={16} />Envoyer sur WhatsApp</a>
        </>} />

      <div className="grid gap-5 xl:grid-cols-[280px_1fr_1fr]">
        <Card title="Équipes" pad={false}>
          <ul className="p-2">
            {[{ id: "tous", nom: "Tout le chantier", n: b.consignes.length }, ...b.equipes.map((e) => ({ id: e.id, nom: e.nom, n: e.consignes.length }))].map((e) => (
              <li key={e.id}>
                <button onClick={() => setTeam(e.id)} className={clsx("flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm", team === e.id ? "bg-night-50 font-semibold text-night-800" : "text-slate-700 hover:bg-slate-50")}>
                  <Users size={16} className="text-slate-400" />
                  <span className="flex-1">{e.nom}</span>
                  <span className="text-xs text-slate-400">{e.n}</span>
                  {sentFor(e.id) && <CheckCircle2 size={15} className="text-emerald-600" />}
                </button>
              </li>
            ))}
          </ul>
        </Card>

        <Card title={eq?.nom ?? "Tout le chantier"} subtitle={`Source : ${b.llm && team === "tous" ? "LLM Darija local + règles" : b.source}`}
          actions={
            <div className="flex rounded-lg border border-slate-200 p-0.5 text-sm">
              {(["latin", "arabe"] as Script[]).map((s) => (
                <button key={s} onClick={() => setScript(s)} className={clsx("rounded-md px-2.5 py-1", script === s ? "bg-night-900 text-white" : "text-slate-600")}>{s === "latin" ? "Latin" : "عربية"}</button>
              ))}
            </div>
          }>
          <div dir={script === "arabe" ? "rtl" : "ltr"} lang={script === "arabe" ? "ar" : "fr"}
            className={clsx("whitespace-pre-wrap rounded-xl bg-night-700 p-5 leading-relaxed text-white", script === "arabe" ? "text-right font-[Tahoma] text-[1.08rem]" : "text-[1rem]")}>
            {b.llm && team === "tous" && script === "latin" ? b.llm : text}
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <button onClick={async () => { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 1500); }} className="btn-ghost py-1.5"><Copy size={15} />{copied ? "Copié" : "Copier"}</button>
            <button onClick={() => { mark("lecture"); }} className="btn-ghost py-1.5"><CheckCircle2 size={15} />Marquer comme lu à l'équipe</button>
            <button onClick={() => { mark("impression"); window.print(); }} className="btn-ghost py-1.5"><Printer size={15} />Imprimer</button>
            {b.llm_disponible && (
              <button disabled={busy} onClick={async () => { setBusy(true); await load(true).finally(() => setBusy(false)); }} className="btn-ghost py-1.5"><Sparkles size={15} />{busy ? "Rédaction…" : "Reformuler avec le LLM"}</button>
            )}
          </div>
          {sentFor(team) && <p className="mt-3 text-sm text-emerald-700">Briefing transmis aujourd'hui à cette équipe.</p>}
        </Card>

        <Card title="Consigne par consigne" subtitle="La mesure, puis la consigne en Darija (latin et arabe)">
          <ol className="space-y-3">
            {consignes.map((c, i) => {
              const m = b.mesures.find((r) => r.code === c.code);
              return (
                <li key={c.code} className="rounded-xl border border-slate-200 p-3">
                  <div className="text-xs font-semibold text-slate-400">{i + 1}. {m?.mesure ?? c.code}</div>
                  <div className="mt-1 text-[0.95rem] font-medium text-slate-800">{c.latin}</div>
                  <div dir="rtl" lang="ar" className="mt-1 text-right font-[Tahoma] text-slate-600">{c.arabe}</div>
                  {m && <div className="mt-1.5 text-xs text-slate-400">{m.equipes.map((e) => EQUIPE_LABEL[e]).join(" · ")}</div>}
                </li>
              );
            })}
          </ol>
          <p className="mt-4 text-xs text-slate-500">Phrases fixes, prêtes hors ligne et à faire relire par un locuteur natif pendant le pilote. Option : un LLM Darija (Atlas-Chat) sur le PC du chantier, nourri uniquement par les règles du référentiel.</p>
        </Card>
      </div>
    </div>
  );
}
