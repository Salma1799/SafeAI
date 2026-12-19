import clsx from "clsx";
import { CheckCircle2, CircleHelp, Copy, MessageCircle, Printer, Sparkles, Users, Volume2, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card, PageHeader, Skeleton } from "../components/ui";
import { api, type Briefing, type Consigne } from "../lib/api";
import { EQUIPE_LABEL } from "../lib/status";
import { useApp } from "../lib/store";
import { speak } from "../lib/voice";

function Question({ c, team, onDone }: { c: Consigne; team: string; onDone: () => void }) {
  const { siteId } = useApp();
  const [res, setRes] = useState<{ choix: number; juste: boolean } | null>(null);
  const q = c.verification;
  return (
    <div className="mt-2 rounded-lg bg-slate-50 p-2.5">
      <div className="flex items-start gap-1.5 text-[0.82rem] font-semibold text-slate-700"><CircleHelp size={14} className="mt-0.5 shrink-0 text-night-500" />{q.question}</div>
      <div className="mt-2 grid gap-1.5">
        {q.choix.map((ch, i) => (
          <button key={i} disabled={!!res} onClick={async () => { const r = await api.quiz(siteId, team, c.code, i); setRes({ choix: i, juste: r.juste }); onDone(); }}
            className={clsx("flex items-center justify-between rounded-lg border px-2.5 py-1.5 text-left text-[0.82rem]",
              !res ? "border-slate-200 bg-white hover:border-night-300" :
                i === q.bonne ? "border-emerald-300 bg-emerald-50 text-emerald-800" :
                  i === res.choix ? "border-red-300 bg-red-50 text-red-700" : "border-slate-200 bg-white text-slate-400")}>
            {ch}
            {res && i === q.bonne && <CheckCircle2 size={14} />}
            {res && i === res.choix && !res.juste && <XCircle size={14} />}
          </button>
        ))}
      </div>
      {res && <div className={clsx("mt-1.5 text-xs font-semibold", res.juste ? "text-emerald-700" : "text-red-700")}>{res.juste ? "Compris." : "À réexpliquer à l'équipe."}</div>}
    </div>
  );
}

export default function BriefingPage() {
  const { siteId } = useApp();
  const [b, setB] = useState<Briefing | null>(null);
  const [team, setTeam] = useState("tous");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const load = (llm = false) => api.briefing(siteId, llm).then(setB);
  useEffect(() => { setB(null); setTeam("tous"); load().catch(() => undefined); }, [siteId]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!b) return <Skeleton className="h-[70vh]" />;

  const eq = b.equipes.find((e) => e.id === team);
  const consignes = eq ? eq.consignes : b.consignes;
  const text = b.llm && team === "tous" ? b.llm : eq ? eq.texte : b.texte;
  const sentFor = (id: string) => b.envoyes.some((e) => e.equipe === id);
  const mark = async (canal: string) => { await api.briefingSent(siteId, team, canal); await load(); };

  return (
    <div>
      <PageHeader title="Briefing du matin"
        subtitle={`${b.chantier} · ${b.mesures.length} consignes tirées du plan du jour, une version par équipe, avec une question pour vérifier que c'est compris`}
        actions={<>
          <button onClick={() => speak(text.split("\n"))} className="btn-ghost"><Volume2 size={16} />Écouter</button>
          <a href={`https://wa.me/?text=${encodeURIComponent(text)}`} target="_blank" rel="noreferrer" onClick={() => mark("whatsapp")} className="btn-primary"><MessageCircle size={16} />Envoyer sur WhatsApp</a>
        </>} />

      {!b.valide && (
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Le plan du jour n'est pas encore validé : le briefing doit reprendre des mesures validées par le chef de chantier ou le HSE.
          <Link to="/prevention" className="font-semibold underline">Valider le plan</Link>
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[260px_1fr_1.1fr]">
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
          <div className="border-t border-slate-100 px-4 py-3 text-xs text-slate-500">
            Questions de vérification aujourd'hui : <b className="text-slate-800">{b.quiz.justes} / {b.quiz.reponses}</b> justes
          </div>
        </Card>

        <Card title={eq?.nom ?? "Tout le chantier"} subtitle={`Source : ${b.llm && team === "tous" ? "IA générative locale, à partir des mesures validées" : b.source}`}>
          <div className="whitespace-pre-wrap rounded-xl bg-night-700 p-5 text-[1rem] leading-relaxed text-white">{text}</div>
          <div className="mt-3 flex flex-wrap gap-2">
            <button onClick={async () => { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 1500); }} className="btn-ghost py-1.5"><Copy size={15} />{copied ? "Copié" : "Copier"}</button>
            <button onClick={() => mark("lecture")} className="btn-ghost py-1.5"><CheckCircle2 size={15} />Marquer comme fait</button>
            <button onClick={() => { mark("impression"); window.print(); }} className="btn-ghost py-1.5"><Printer size={15} />Imprimer</button>
            {b.llm_disponible && (
              <button disabled={busy} onClick={async () => { setBusy(true); await load(true).finally(() => setBusy(false)); }} className="btn-ghost py-1.5"><Sparkles size={15} />{busy ? "Rédaction…" : "Reformuler avec l'IA"}</button>
            )}
          </div>
          {sentFor(team) && <p className="mt-3 text-sm text-emerald-700">Briefing fait aujourd'hui pour cette équipe.</p>}
          <p className="mt-4 text-xs text-slate-500">Les alertes urgentes utilisent toujours un texte fixe, jamais un texte généré. L'IA générative (option, sur le PC du chantier) ne reçoit que les mesures validées.</p>
        </Card>

        <Card title="Consigne par consigne" subtitle="Posez la question à un ouvrier et cliquez sa réponse (aucun nom enregistré)">
          <ol className="space-y-3">
            {consignes.map((c, i) => {
              const m = b.mesures.find((r) => r.code === c.code);
              return (
                <li key={`${team}-${c.code}`} className="rounded-xl border border-slate-200 p-3">
                  <div className="text-xs font-semibold text-slate-400">{i + 1}. {m?.mesure ?? c.code}</div>
                  <div className="mt-1 text-[0.95rem] font-medium text-slate-800">{c.texte}</div>
                  {m && <div className="mt-1 text-xs text-slate-400">{m.equipes.map((e) => EQUIPE_LABEL[e]).join(" · ")}</div>}
                  <Question c={c} team={team} onDone={() => load()} />
                </li>
              );
            })}
          </ol>
        </Card>
      </div>
    </div>
  );
}
