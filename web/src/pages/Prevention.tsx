import clsx from "clsx";
import { BadgeCheck, Download, MessageCircle, ShieldCheck, Undo2, Volume2 } from "lucide-react";
import { useEffect, useState } from "react";
import { CartesianGrid, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from "recharts";
import { Card, PageHeader, Skeleton } from "../components/ui";
import { api, type Plan, type PlanRow } from "../lib/api";
import { QUAD_STYLE } from "../lib/status";
import { useApp } from "../lib/store";
import { speak } from "../lib/voice";

function Quadrant({ i, plan, onToggle }: { i: number; plan: Plan; onToggle: (r: PlanRow) => void }) {
  const rows = plan.rows.filter((r) => r.quadrant === i);
  const st = QUAD_STYLE[i];
  return (
    <div className={clsx("rounded-2xl border-2 p-4", st.border, st.bg)}>
      <div className="flex items-baseline justify-between">
        <h2 className="text-base">{plan.quadrants[i].nom}</h2>
        <span className="text-sm font-semibold text-slate-500">{rows.filter((r) => r.fait).length}/{rows.length}</span>
      </div>
      <div className="text-xs text-slate-500">{plan.quadrants[i].sous_titre}</div>
      <ul className="mt-3 space-y-2">
        {rows.length === 0 && <li className="text-sm text-slate-400">Aucune mesure</li>}
        {rows.map((r) => (
          <li key={r.code} className="flex items-start gap-2.5 rounded-xl bg-white/80 p-2.5">
            <input type="checkbox" checked={r.fait} onChange={() => onToggle(r)} className="mt-1" />
            <div className="min-w-0">
              <div className={clsx("text-[0.9rem] leading-snug", r.fait ? "text-slate-400 line-through" : "font-medium text-slate-800")}>
                {r.mesure}{r.obligatoire && <span className="chip ml-1.5 bg-night-50 px-1.5 text-[0.65rem] text-night-700">Obligatoire</span>}
              </div>
              <div className="text-xs text-slate-500">{r.type} · {r.responsable} · {r.ordre_grandeur}{r.aujourdhui && <b className="ml-1 text-brand-600">· du jour</b>}</div>
              <div className="text-[0.7rem] text-slate-400">Parce que : {r.origine.toLowerCase()}</div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Funnel({ plan }: { plan: Plan }) {
  const steps = [
    { n: plan.catalogue, l: "mesures au référentiel", s: "règles écrites, sans IA" },
    { n: plan.possibles, l: "mesures possibles", s: "sur ce chantier" },
    { n: plan.du_jour.length, l: "à faire aujourd'hui", s: "urgent et peu coûteux d'abord" },
  ];
  return (
    <div className="card mb-5 grid grid-cols-1 gap-3 p-4 md:grid-cols-3">
      {steps.map((st, i) => (
        <div key={i} className={clsx("rounded-xl p-4", i === 2 ? "border-2 border-site-400 bg-site-50" : "bg-slate-50")}>
          <div className={clsx("font-display text-4xl font-extrabold", i === 2 ? "text-night-600" : "text-slate-700")}>{st.n}</div>
          <div className="mt-1 font-semibold text-slate-800">{st.l}</div>
          <div className="text-xs text-slate-500">{st.s}</div>
        </div>
      ))}
    </div>
  );
}

function ValidationCard({ plan, siteId, onChange }: { plan: Plan; siteId: string; onChange: () => void }) {
  const { user } = useApp();
  const [par, setPar] = useState(user?.nom ?? "");
  const [com, setCom] = useState("");
  const v = plan.validation;
  const today = plan.du_jour.map((c) => plan.rows.find((r) => r.code === c)!).filter(Boolean);
  return (
    <Card title="Plan du jour" subtitle="L'IA propose et alerte ; le chef de chantier ou le HSE décide"
      actions={v ? <span className="chip bg-emerald-50 text-emerald-700"><BadgeCheck size={14} />Validé</span> : <span className="chip bg-amber-50 text-amber-700">À valider</span>}>
      <ol className="space-y-1.5 text-sm">
        {today.map((r, i) => (
          <li key={r.code} className="flex gap-2"><span className="w-4 text-slate-400">{i + 1}.</span>
            <span className={r.fait ? "text-slate-400 line-through" : "text-slate-800"}>{r.mesure}
              <span className={clsx("chip ml-1.5 px-1.5 text-[0.65rem]", r.type.startsWith("Protection") ? "bg-night-50 text-night-700" : r.type.startsWith("Organisation") ? "bg-slate-100 text-slate-600" : "bg-site-100 text-site-700")}>{r.type.split(" ")[0] === "Équipement" ? "EPI" : r.type.split(" ")[0] === "Protection" ? "Collectif" : "Organisation"}</span></span></li>
        ))}
      </ol>
      {v ? (
        <div className="mt-4 flex items-center justify-between gap-3 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-800">
          <span><ShieldCheck size={15} className="mr-1 inline" />Validé par <b>{v.par}</b> à {v.a.slice(11, 16)}{v.commentaire && ` · « ${v.commentaire} »`}</span>
          <button onClick={async () => { await api.unvalidate(siteId); onChange(); }} className="btn-ghost py-1"><Undo2 size={14} />Annuler</button>
        </div>
      ) : (
        <form className="mt-4 grid gap-2" onSubmit={async (e) => { e.preventDefault(); await api.validate(siteId, par, com); onChange(); }}>
          <input value={par} onChange={(e) => setPar(e.target.value)} placeholder="Nom du responsable HSE" required minLength={2} />
          <input value={com} onChange={(e) => setCom(e.target.value)} placeholder="Commentaire (facultatif)" />
          <button className="btn-dark"><BadgeCheck size={16} />Valider le plan du jour</button>
        </form>
      )}
    </Card>
  );
}

export default function Prevention() {
  const { siteId, site, refresh } = useApp();
  const [plan, setPlan] = useState<Plan | null>(null);
  const load = () => api.plan(siteId).then(setPlan);
  useEffect(() => { load().catch(() => undefined); }, [siteId]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!plan || !site) return <Skeleton className="h-[70vh]" />;
  const toggle = async (r: PlanRow) => { await api.toggle(siteId, r.code); await load(); refresh(); };
  const done = plan.rows.filter((r) => r.fait).length;
  const bubbles = Object.values(plan.rows.reduce<Record<string, { x: number; y: number; z: number; q: number; names: string[] }>>((acc, r) => {
    const k = `${r.cout_niveau}-${r.criticite}`;
    acc[k] ??= { x: r.cout_niveau, y: r.criticite, z: 0, q: r.quadrant, names: [] };
    acc[k].z += 1;
    acc[k].names.push(r.mesure);
    return acc;
  }, {}));

  return (
    <div>
      <PageHeader title="Plan de prévention" subtitle={`${site.nom} · ${plan.possibles} mesures possibles, ${plan.du_jour.length} à faire aujourd'hui · calculé en ${plan.calcule_en_ms} ms`}
        actions={<>
          <a href={`/api/sites/${siteId}/plan.pdf`} className="btn-primary"><Download size={16} />PDF à signer</a>
          <a href={`https://wa.me/?text=${encodeURIComponent(plan.briefing)}`} target="_blank" rel="noreferrer" className="btn-ghost"><MessageCircle size={16} />WhatsApp</a>
        </>} />
      <Funnel plan={plan} />
      <div className="mb-5 card flex flex-wrap items-center gap-4 p-4">
        <div className="flex-1">
          <div className="flex justify-between text-sm"><span className="font-semibold text-slate-700">Avancement du plan</span><span className="text-slate-500">{done} / {plan.rows.length} mesures faites</span></div>
          <div className="mt-2 h-2.5 rounded-full bg-slate-100"><div className="h-full rounded-full bg-emerald-500 transition-all" style={{ width: `${(100 * done) / plan.rows.length}%` }} /></div>
        </div>
        <div className="text-sm text-slate-500">Pyramide : protection collective, puis organisation, puis EPI · criticité = gravité × niveau de risque (modèle, météo, caméras)</div>
      </div>
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1.5fr_1fr]">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {[0, 1, 2, 3].map((i) => <Quadrant key={i} i={i} plan={plan} onToggle={toggle} />)}
        </div>
        <div className="space-y-5">
          <ValidationCard plan={plan} siteId={siteId} onChange={load} />
          <Card title="Matrice criticité × coût" subtitle="Chaque bulle regroupe des mesures · survolez pour les lire">
            <div className="h-72">
              <ResponsiveContainer>
                <ScatterChart margin={{ top: 10, right: 10, bottom: 10, left: -10 }}>
                  <CartesianGrid stroke="#eef1f5" />
                  <XAxis type="number" dataKey="x" domain={[0.5, 3.5]} ticks={[1, 2, 3]} tickFormatter={(v) => ["", "Coût faible", "Moyen", "Élevé"][v]} tick={{ fontSize: 12 }} />
                  <YAxis type="number" dataKey="y" domain={[0, 17]} ticks={[0, 4, 8, 12, 16]} tick={{ fontSize: 12 }} label={{ value: "Criticité", angle: -90, position: "insideLeft", offset: 22, fontSize: 12 }} />
                  <ZAxis type="number" dataKey="z" range={[220, 1400]} />
                  <ReferenceLine y={11.5} stroke="#cbd2dc" strokeDasharray="4 3" />
                  <ReferenceLine x={1.5} stroke="#cbd2dc" strokeDasharray="4 3" />
                  <Tooltip content={({ payload }) => payload?.[0] ? (
                    <div className="max-w-xs rounded-xl border border-slate-200 bg-white p-3 text-xs shadow-lift">
                      {(payload[0].payload.names as string[]).map((n) => <div key={n}>• {n}</div>)}
                    </div>) : null} />
                  {[0, 1, 2, 3].map((q) => (
                    <Scatter key={q} data={bubbles.filter((b) => b.q === q)} fill={QUAD_STYLE[q].dot} fillOpacity={0.85} />
                  ))}
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card title="Briefing du matin" subtitle="À lire à l'équipe ou à partager"
            actions={<button onClick={() => speak(plan.briefing.split("\n").filter(Boolean))} className="btn-ghost py-1.5"><Volume2 size={16} />Lire</button>}>
            <pre className="whitespace-pre-wrap rounded-xl border border-dashed border-night-200 bg-night-50/50 p-4 font-sans text-[0.9rem] text-slate-700">{plan.briefing}</pre>
          </Card>
        </div>
      </div>
    </div>
  );
}
