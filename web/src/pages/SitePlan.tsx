import clsx from "clsx";
import { Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Card, PageHeader, Skeleton, StatusPill } from "../components/ui";
import { api, type Device, type Status } from "../lib/api";
import { KIND_LABEL, STATUS, STATUS_ORDER, fmtFloor, riskLevel } from "../lib/status";
import { useApp } from "../lib/store";

const DEV_ICON: Record<string, string> = { camera: "📹", drone: "🛸", phone: "📱", wind: "🌬️" };

export default function SitePlan() {
  const { site, points, siteId } = useApp();
  const [devices, setDevices] = useState<Device[]>([]);
  const [filter, setFilter] = useState<Status | "all">("all");
  const [q, setQ] = useState("");
  const [sel, setSel] = useState<number | null>(null);
  const nav = useNavigate();
  useEffect(() => { api.devices(siteId).then(setDevices).catch(() => undefined); setSel(null); }, [siteId]);

  const list = useMemo(() => points.filter((p) => (filter === "all" || p.status === filter) &&
    (!q || String(p.n) === q.trim() || p.label.toLowerCase().includes(q.toLowerCase()) || p.title.toLowerCase().includes(q.toLowerCase()))),
  [points, filter, q]);

  if (!site) return <Skeleton className="h-[70vh]" />;
  const zs = site.zones.map((z) => z.rect);
  const minX = Math.min(...zs.map((r) => r[0])) - 4, maxX = Math.max(...zs.map((r) => r[2])) + 4;
  const minY = Math.min(...zs.map((r) => r[1])) - 4, maxY = Math.max(...zs.map((r) => r[3])) + 4;
  const W = maxX - minX, H = maxY - minY;
  const X = (x: number) => x - minX;
  const Y = (y: number) => maxY - y;
  const b = site.building;
  const selected = points.find((p) => p.n === sel);

  return (
    <div>
      <PageHeader title="Plan interactif" subtitle="Vue de dessus du chantier : zones, points de contrôle et appareils" />
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1fr_380px]">
        <div className="card relative overflow-hidden p-3">
          <svg viewBox={`0 0 ${W} ${H}`} className="h-[calc(100vh-230px)] min-h-[520px] w-full rounded-xl bg-[#e9e3d6]">
            <defs>
              <pattern id="grid" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M5 0H0V5" fill="none" stroke="#d6cdbb" strokeWidth="0.12" /></pattern>
              <pattern id="hatch" width="1.4" height="1.4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.4" stroke="#b9ad97" strokeWidth="0.35" /></pattern>
            </defs>
            <rect x="0" y="0" width={W} height={H} fill="url(#grid)" />
            {site.zones.map((z) => {
              const [x0, y0, x1, y1] = z.rect;
              const c = riskLevel(z.score).color;
              return (
                <g key={z.id}>
                  <rect x={X(x0)} y={Y(y1)} width={x1 - x0} height={y1 - y0} fill={c} fillOpacity={z.score == null ? 0.06 : 0.16} stroke={c} strokeOpacity={0.5} strokeWidth={0.25} strokeDasharray="1 0.6" rx={0.6} />

                </g>
              );
            })}
            {/* Bâtiment ou fouille */}
            <rect x={X(b.x)} y={Y(b.y + b.d)} width={b.w} height={b.d} fill={b.pit ? "url(#hatch)" : "#c9c5bd"} stroke="#7c766b" strokeWidth={0.35} />
            {!b.pit && Array.from({ length: Math.floor(b.w / 5) + 1 }).map((_, i) => Array.from({ length: Math.floor(b.d / 4) + 1 }).map((__, j) => (
              <rect key={`${i}${j}`} x={X(b.x + i * 5) - 0.25} y={Y(b.y + j * 4) - 0.25} width={0.5} height={0.5} fill="#8d877b" />
            )))}
            {site.crane && (
              <g>
                <circle cx={X(site.crane.x)} cy={Y(site.crane.y)} r={site.crane.jib} fill="#f5a700" fillOpacity={0.06} stroke="#f5a700" strokeWidth={0.3} strokeDasharray="1.2 0.8" />
                <rect x={X(site.crane.x) - 1} y={Y(site.crane.y) - 1} width={2} height={2} fill="#f5a700" />
                <text x={X(site.crane.x) + 1.6} y={Y(site.crane.y) + 0.6} fontSize="1.5" fill="#9a6b00" fontWeight="700">Grue G1</text>
              </g>
            )}
            {devices.map((d) => (
              <g key={d.id}><text x={X(d.pos[0])} y={Y(d.pos[1])} fontSize="2.2" textAnchor="middle">{DEV_ICON[d.type] ?? "📷"}</text></g>
            ))}
            {list.map((p) => {
              const c = STATUS[p.status].color;
              const on = sel === p.n;
              return (
                <g key={p.n} onClick={() => setSel(p.n)} className="cursor-pointer">
                  {p.status === "danger" && <circle cx={X(p.x)} cy={Y(p.y)} r={2.6} fill={c} fillOpacity={0.18} />}
                  <circle cx={X(p.x)} cy={Y(p.y)} r={on ? 1.9 : 1.45} fill={c} stroke="white" strokeWidth={0.35} />
                  <text x={X(p.x)} y={Y(p.y) + 0.55} fontSize="1.5" fontWeight="700" textAnchor="middle" fill="white">{p.n}</text>
                </g>
              );
            })}
            {site.zones.map((z) => {
              const [, y0, x1] = z.rect;
              const c = riskLevel(z.score).color;
              return (
                <g key={"l" + z.id}>
                  <text x={X(x1) - 0.8} y={Y(y0) - 0.9} fontSize="1.35" fontWeight="700" fill="#3d4452" textAnchor="end" stroke="#f4efe5" strokeWidth={0.5} paintOrder="stroke">{z.nom}</text>
                  {z.score != null && <text x={X(x1) - 0.8} y={Y(y0) - 2.6} fontSize="1.25" fontWeight="700" fill={c} textAnchor="end" stroke="#f4efe5" strokeWidth={0.5} paintOrder="stroke">Indice {Math.round(z.score)}/100</text>}
                </g>
              );
            })}
            <g transform={`translate(${W - 7}, 5)`}><path d="M0 -3 L1.2 1 L0 0.2 L-1.2 1 Z" fill="#3d4452" /><text y="3" fontSize="1.6" textAnchor="middle" fill="#3d4452" fontWeight="700">N</text></g>
            <g transform={`translate(3, ${H - 3})`}><rect width="10" height="0.5" fill="#3d4452" /><text y="-0.8" fontSize="1.4" fill="#3d4452">10 m</text></g>
          </svg>
        </div>

        <div className="space-y-4">
          <Card pad={false}>
            <div className="space-y-3 p-4">
              <div className="relative">
                <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="N° du point ou mot-clé (ex. 3, trémie)" className="w-full pl-9" />
              </div>
              <div className="flex flex-wrap gap-1.5">
                <button onClick={() => setFilter("all")} className={clsx("chip border", filter === "all" ? "border-night-900 bg-night-900 text-white" : "border-slate-200 bg-white text-slate-600")}>Tous {points.length}</button>
                {STATUS_ORDER.map((s) => (
                  <button key={s} onClick={() => setFilter(s)} className={clsx("chip border", filter === s ? "border-night-900 bg-night-900 text-white" : "border-slate-200 bg-white text-slate-600")}>
                    <span className="h-2 w-2 rounded-full" style={{ background: STATUS[s].color }} />{STATUS[s].label} {site.counts[s]}
                  </button>
                ))}
              </div>
            </div>
            <ul className="panel-scroll max-h-[46vh] divide-y divide-slate-100 overflow-y-auto border-t border-slate-100">
              {list.map((p) => (
                <li key={p.n}>
                  <button onClick={() => setSel(p.n)} className={clsx("flex w-full items-start gap-3 px-4 py-3 text-left hover:bg-slate-50", sel === p.n && "bg-slate-50")}>
                    <span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full text-xs font-bold text-white" style={{ background: STATUS[p.status].color }}>{p.n}</span>
                    <div className="min-w-0">
                      <div className="truncate text-sm font-semibold text-slate-800">{p.title}</div>
                      <div className="truncate text-xs text-slate-500">{p.label}</div>
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          </Card>
          {selected && (
            <Card title={`Point n°${selected.n}`} subtitle={`${KIND_LABEL[selected.kind]} · ${fmtFloor(selected.floor)}`} actions={<StatusPill status={selected.status} />}>
              <div className="font-semibold text-slate-900">{selected.title}</div>
              <p className="mt-1 text-sm text-slate-600">{selected.description}</p>
              <button onClick={() => nav(`/point/${selected.n}`)} className="btn-dark mt-4 w-full">Ouvrir la fiche</button>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
