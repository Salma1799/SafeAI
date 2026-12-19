import clsx from "clsx";
import { Box, Layers, Map as MapIcon, Volume2, X } from "lucide-react";
import { Suspense, lazy, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { PageHeader, Skeleton } from "../components/ui";
import { api, type Device, type Status } from "../lib/api";
import { KIND_LABEL, STATUS, STATUS_ORDER, fmtFloor, riskLevel } from "../lib/status";
import { useApp } from "../lib/store";
import { speak } from "../lib/voice";

const SiteTwin3D = lazy(() => import("../twin/SiteTwin3D"));

export default function Twin() {
  const { site, points, siteId } = useApp();
  const [devices, setDevices] = useState<Device[]>([]);
  const [filter, setFilter] = useState<Set<Status>>(new Set(STATUS_ORDER));
  const [sel, setSel] = useState<number | null>(null);
  const [top, setTop] = useState(false);
  const nav = useNavigate();
  useEffect(() => { api.devices(siteId).then(setDevices).catch(() => undefined); setSel(null); }, [siteId]);
  const p = points.find((x) => x.n === sel);
  const counts = useMemo(() => Object.fromEntries(STATUS_ORDER.map((s) => [s, points.filter((p) => p.status === s).length])), [points]);
  if (!site) return <Skeleton className="h-[70vh]" />;
  const toggle = (s: Status) => {
    const n = new Set(filter);
    if (n.has(s)) n.delete(s); else n.add(s);
    setFilter(n);
  };
  return (
    <div>
      <PageHeader title="3D du chantier" subtitle={`${site.nom} — ${site.ville} · les points de contrôle placés sur le chantier (scénario simulé), suivis par les caméras, le drone et le chef de chantier`} />
      <div className="relative h-[calc(100vh-200px)] min-h-[560px] overflow-hidden rounded-2xl border border-slate-200 bg-[#dfe9f3] shadow-card">
        <Suspense fallback={<div className="grid h-full place-items-center text-slate-500">Chargement de la 3D du chantier…</div>}>
          <SiteTwin3D site={site} points={points} devices={devices} filter={filter} selected={sel} onSelect={setSel} topView={top} />
        </Suspense>

        <div className="absolute left-4 top-4 z-30 flex flex-wrap gap-2">
          {STATUS_ORDER.map((s) => (
            <button key={s} onClick={() => toggle(s)}
              className={clsx("flex items-center gap-2 rounded-full px-3 py-1.5 text-sm font-semibold shadow-md backdrop-blur transition",
                filter.has(s) ? "bg-night-900/85 text-white" : "bg-white/70 text-slate-400 line-through")}>
              <span className="h-3.5 w-3.5 rounded-full border-2 border-white" style={{ background: STATUS[s].color }} />
              {STATUS[s].label} <span className="opacity-70">{counts[s]}</span>
            </button>
          ))}
        </div>

        <div className="absolute right-4 top-4 z-30 flex overflow-hidden rounded-xl border border-slate-200 bg-white shadow-md">
          <button onClick={() => setTop(false)} className={clsx("flex items-center gap-1.5 px-3 py-2 text-sm font-semibold", !top ? "bg-night-900 text-white" : "text-slate-600")}><Box size={16} />3D</button>
          <button onClick={() => setTop(true)} className={clsx("flex items-center gap-1.5 px-3 py-2 text-sm font-semibold", top ? "bg-night-900 text-white" : "text-slate-600")}><MapIcon size={16} />Dessus</button>
        </div>

        <div className="absolute bottom-4 left-4 z-30 w-72 rounded-2xl border border-white/60 bg-white/90 p-4 shadow-lift backdrop-blur">
          <div className="mb-2 flex items-center gap-2 text-sm font-bold text-slate-800"><Layers size={16} />Indice de risque par zone (modèle)</div>
          {site.zones.map((z) => {
            const r = riskLevel(z.score);
            return (
              <div key={z.id} className="mb-2">
                <div className="flex justify-between text-[0.82rem]"><span className="text-slate-600">{z.nom}</span>
                  <span className="font-semibold" style={{ color: r.color }}>{z.score == null ? "—" : `${Math.round(z.score)}/100`}</span></div>
                <div className="mt-1 h-1.5 rounded-full bg-slate-100"><div className="h-full rounded-full" style={{ width: `${z.score ?? 0}%`, background: r.color }} /></div>
              </div>
            );
          })}
          <div className="mt-2 text-[0.72rem] text-slate-500">Estimé par le modèle selon la météo, les engins et l'organisation.</div>
        </div>

        <div className="absolute bottom-4 right-4 rounded-full bg-night-900/80 px-3 py-1.5 text-xs text-white/90">
          Glisser pour tourner · molette pour zoomer · clic sur une épingle pour ouvrir le point
        </div>

        {p && (
          <div className="absolute left-1/2 top-20 z-30 w-[380px] -translate-x-1/2 rounded-2xl border border-slate-200 bg-white p-5 shadow-lift">
            <button onClick={() => setSel(null)} className="absolute right-3 top-3 rounded-lg p-1 text-slate-400 hover:bg-slate-100"><X size={18} /></button>
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Point n°{p.n} · {KIND_LABEL[p.kind]} · {fmtFloor(p.floor)}</div>
            <div className="mt-1 flex items-start gap-2">
              <span className="mt-1 h-3 w-3 shrink-0 rounded-full" style={{ background: STATUS[p.status].color }} />
              <div className="font-display text-lg font-bold leading-snug" style={{ color: STATUS[p.status].color }}>{p.title}</div>
            </div>
            <p className="mt-2 text-[0.93rem] text-slate-600">{p.description}</p>
            <p className="mt-2 rounded-xl bg-slate-50 p-3 text-[0.9rem] text-slate-700"><b>À faire :</b> {p.advice}</p>
            <div className="mt-4 flex gap-2">
              <button onClick={() => nav(`/point/${p.n}`)} className="btn-dark flex-1">Ouvrir la fiche</button>
              <button onClick={() => speak(`Point numéro ${p.n}. ${p.title}. ${p.advice}`)} className="btn-ghost"><Volume2 size={16} />Écouter</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
