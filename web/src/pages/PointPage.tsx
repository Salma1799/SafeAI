import clsx from "clsx";
import { ArrowLeft, Camera, Check, CheckCircle2, CircleSlash, ClipboardCheck, Clock, MapPin, Volume2, Wrench } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Card, PageHeader, Skeleton, StatusPill } from "../components/ui";
import { api, type PlanRow, type PointDetail } from "../lib/api";
import { KIND_LABEL, STATUS, ZONE_LABEL, ago, fmtFloor } from "../lib/status";
import { useApp } from "../lib/store";
import { speak } from "../lib/voice";

const SOURCE: Record<string, string> = {
  CAM_GRUE: "Caméra de la grue", CAM_ENTREE: "Caméra de l'entrée", CAM_RAMPE: "Caméra de la rampe", DRONE_01: "Drone de contrôle",
  TEL_CHEF: "Photo du chef de chantier", CHEF: "Chef de chantier",
};

export default function PointPage() {
  const { n } = useParams();
  const { siteId, refresh } = useApp();
  const [p, setP] = useState<PointDetail | null>(null);
  const [row, setRow] = useState<PlanRow | null>(null);
  const [err, setErr] = useState("");
  const load = async () => {
    try {
      const [pt, plan] = await Promise.all([api.point(siteId, Number(n)), api.plan(siteId)]);
      setP(pt);
      setRow(plan.rows.find((r) => r.code === pt.mesure) ?? null);
    } catch (e) { setErr((e as Error).message); }
  };
  useEffect(() => { load(); }, [siteId, n]); // eslint-disable-line react-hooks/exhaustive-deps

  if (err) return <div className="card p-6 text-slate-600">Ce point n'existe pas sur ce chantier. <Link className="text-brand-600 underline" to="/plan-chantier">Retour au plan</Link></div>;
  if (!p) return <Skeleton className="h-96" />;
  const c = STATUS[p.status].color;

  return (
    <div>
      <Link to="/3d-chantier" className="mb-3 inline-flex items-center gap-1.5 text-sm font-semibold text-slate-500 hover:text-slate-800"><ArrowLeft size={16} />Retour à la 3D du chantier</Link>
      <PageHeader
        title={<span className="flex items-center gap-3">Point n°{p.n} · {p.label}</span>}
        subtitle={`${KIND_LABEL[p.kind]} · ${ZONE_LABEL[p.zone]} · ${fmtFloor(p.floor)}`}
        actions={<><StatusPill status={p.status} /><button onClick={() => speak(`Point numéro ${p.n}. ${p.title}. ${p.description} À faire : ${p.advice}`)} className="btn-ghost"><Volume2 size={16} />Écouter</button></>}
      />
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1.4fr_1fr]">
        <div className="space-y-5">
          <div className="card overflow-hidden">
            <div className="flex items-center gap-3 px-5 py-4" style={{ background: c + "12", borderBottom: `1px solid ${c}33` }}>
              <span className="grid h-10 w-10 place-items-center rounded-full text-white" style={{ background: c }}>!</span>
              <div>
                <div className="font-display text-lg font-bold" style={{ color: c }}>{p.title}</div>
                <div className="text-sm text-slate-600">Dernier constat {ago(p.observed_at)}</div>
              </div>
            </div>
            <div className="grid grid-cols-1 gap-4 p-5 md:grid-cols-2">
              <div>
                <div className="mb-1 text-xs font-bold uppercase tracking-wide text-slate-400">Constat</div>
                <p className="text-slate-700">{p.description}</p>
                <div className="mt-3 flex flex-wrap gap-2 text-sm text-slate-500">
                  <span className="inline-flex items-center gap-1.5"><Camera size={15} />{SOURCE[p.source] ?? p.source}</span>
                  <span className="inline-flex items-center gap-1.5"><MapPin size={15} />x {p.x} m · y {p.y} m · {fmtFloor(p.floor)}</span>
                </div>
              </div>
              <div className="rounded-xl bg-slate-50 p-4">
                <div className="mb-1 text-xs font-bold uppercase tracking-wide text-slate-400">À faire maintenant</div>
                <p className="font-medium text-slate-800">{p.advice}</p>
              </div>
            </div>
          </div>

          <Card title="Mesure du plan de prévention" subtitle="Le point est relié à une mesure du plan, classée urgence × coût">
            {row ? (
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="max-w-xl">
                  <div className="font-semibold text-slate-900">{row.mesure}</div>
                  <div className="mt-1 text-sm text-slate-500">{row.risque} · criticité {row.criticite}/16 · coût {row.cout.toLowerCase()} ({row.ordre_grandeur}) · {row.responsable}</div>
                  <div className="mt-2 flex gap-2">
                    <span className="chip bg-brand-50 text-brand-700">{row.priorite}</span>
                    {row.obligatoire && <span className="chip bg-night-50 text-night-700">Obligatoire</span>}
                  </div>
                </div>
                <button onClick={async () => { await api.toggle(siteId, row.code); await load(); refresh(); }}
                  className={row.fait ? "btn border border-emerald-300 bg-emerald-50 text-emerald-800" : "btn-primary"}>
                  {row.fait ? <><CheckCircle2 size={16} />Mesure faite</> : <><ClipboardCheck size={16} />Marquer comme faite</>}
                </button>
              </div>
            ) : <div className="text-sm text-slate-500">Mesure {p.mesure_detail?.mesure ?? p.mesure} : non retenue dans le plan d'aujourd'hui.</div>}
          </Card>
          {p.status !== "securise" && (
            <Card title="Validation du constat" subtitle="Le détecteur signale, le chef décide : votre réponse est comptée dans les rapports">
              <div className="flex flex-wrap gap-2">
                {([["confirme", "Confirmé sur place", <Check size={15} key="c" />], ["corrige", "Corrigé", <Wrench size={15} key="w" />], ["fausse_alerte", "Fausse détection", <CircleSlash size={15} key="f" />]] as const).map(([v, l, ic]) => (
                  <button key={v} onClick={async () => { await api.verify(siteId, p.n, v); setP({ ...p, verification: { verdict: v, a: new Date().toISOString() } }); refresh(); }}
                    className={clsx("btn border", p.verification?.verdict === v ? "border-night-800 bg-night-800 text-white" : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50")}>{ic}{l}</button>
                ))}
              </div>
              {p.verification && <p className="mt-2 text-xs text-slate-500">Validé {ago(p.verification.a)}.</p>}
            </Card>
          )}
        </div>

        <Card title="Historique du point" subtitle="Les trois derniers constats">
          <ol className="relative ml-3 border-l-2 border-slate-200">
            {[...p.history].reverse().map((h, i) => (
              <li key={i} className="mb-5 ml-5">
                <span className="absolute -left-[9px] mt-1 h-4 w-4 rounded-full border-2 border-white" style={{ background: STATUS[h.status].color }} />
                <div className="flex items-center gap-2 text-sm text-slate-500"><Clock size={14} />{new Date(h.date).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" })}</div>
                <div className="mt-1"><StatusPill status={h.status} small /></div>
              </li>
            ))}
          </ol>
          <p className="text-xs text-slate-500">Chaque nouvelle image des caméras ou du drone met à jour l'état du point.</p>
        </Card>
      </div>
    </div>
  );
}
