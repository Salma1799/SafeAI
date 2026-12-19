import { AlertTriangle, CheckCircle2, ClipboardCheck, CloudSun, ShieldCheck, Wind } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { Card, LevelBadge, PageHeader, Skeleton, StatCard } from "../components/ui";
import { api, type Plan, type Weather } from "../lib/api";
import { STATUS, STATUS_ORDER, ago, riskLevel } from "../lib/status";
import { useApp } from "../lib/store";

const JOURS = ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"];
const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];

export default function Dashboard() {
  const { site, points, alerts, siteId, user } = useApp();
  const [plan, setPlan] = useState<Plan | null>(null);
  const [w, setW] = useState<Weather | null>(null);
  useEffect(() => {
    api.plan(siteId).then(setPlan).catch(() => undefined);
    api.weather(siteId).then(setW).catch(() => undefined);
  }, [siteId]);
  if (!site) return <div className="grid gap-4"><Skeleton className="h-24" /><Skeleton className="h-64" /></div>;

  const d = new Date();
  const today = plan?.rows.filter((r) => r.quadrant === 0) ?? [];
  const doneToday = today.filter((r) => r.fait).length;
  const secure = site.counts.securise;
  const total = points.length || 1;
  const pie = STATUS_ORDER.map((s) => ({ name: STATUS[s].label, value: site.counts[s], color: STATUS[s].color }));
  const urgent = alerts.filter((a) => a.niveau === "urgent");

  const toggle = async (code: string) => {
    await api.toggle(siteId, code);
    setPlan(await api.plan(siteId));
  };

  return (
    <div>
      <PageHeader
        title={`Bonjour ${user?.nom?.split(" ")[0] ?? ""} 👋`}
        subtitle={`${JOURS[d.getDay()][0].toUpperCase() + JOURS[d.getDay()].slice(1)} ${d.getDate()} ${MOIS[d.getMonth()]} ${d.getFullYear()} · ${site.nom}, ${site.ville} · ${site.description}`}
        actions={<><Link to="/jumeau" className="btn-ghost">Ouvrir le jumeau 3D</Link><Link to="/prevention" className="btn-primary">Plan de prévention</Link></>}
      />

      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="Points sécurisés" value={secure} unit={`/ ${points.length}`} sub={`${Math.round((100 * secure) / total)} % du chantier`} icon={<ShieldCheck size={19} />} tone="#2e9d46" pct={(100 * secure) / total} />
        <StatCard label="Dangers à traiter" value={site.counts.danger} sub={`${site.counts.attention} à surveiller · ${site.counts.a_verifier} à vérifier`} icon={<AlertTriangle size={19} />} tone="#d92d20" pct={(100 * site.counts.danger) / total} />
        <StatCard label="Mesures du jour faites" value={doneToday} unit={`/ ${today.length}`} sub="urgentes et peu coûteuses" icon={<ClipboardCheck size={19} />} tone="#2f528a" pct={today.length ? (100 * doneToday) / today.length : 0} />
        {w?.available && w.today ? (
          <StatCard label="Météo du jour" value={`${Math.round(w.today.temp_max)}°`} unit={w.today.icon} sub={`${w.today.label} · rafales ${Math.round(w.today.rafales)} km/h`} icon={<CloudSun size={19} />} tone="#c98a00" />
        ) : (
          <StatCard label="Météo du jour" value="—" sub="Open-Meteo indisponible" icon={<CloudSun size={19} />} tone="#c98a00" />
        )}
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1.25fr_1fr]">
        <Card title="À faire aujourd'hui" subtitle="Les mesures urgentes et peu coûteuses, dans l'ordre · cochez quand c'est fait"
          actions={<Link to="/prevention" className="whitespace-nowrap text-sm font-semibold text-brand-600 hover:underline">Tout le plan</Link>}>
          {!plan ? <Skeleton className="h-40" /> : (
            <ul className="divide-y divide-slate-100">
              {today.map((r, i) => (
                <li key={r.code} className="flex items-start gap-3 py-3">
                  <input type="checkbox" checked={r.fait} onChange={() => toggle(r.code)} className="mt-1" />
                  <div className="flex-1">
                    <div className={r.fait ? "text-slate-400 line-through" : "font-medium text-slate-800"}>
                      <span className="mr-1.5 text-slate-400">{i + 1}.</span>{r.mesure}
                      {r.obligatoire && <span className="chip ml-2 bg-night-50 text-night-700">Obligatoire</span>}
                    </div>
                    <div className="text-[0.82rem] text-slate-500">{r.risque} · {r.responsable} · {r.ordre_grandeur}</div>
                  </div>
                  {r.fait && <CheckCircle2 size={18} className="mt-0.5 text-emerald-600" />}
                </li>
              ))}
            </ul>
          )}
        </Card>

        <div className="grid gap-5">
          <Card title="État des points de contrôle" subtitle={`${points.length} points suivis par les caméras, le drone et le chef`}>
            <div className="flex items-center gap-4">
              <div className="h-40 w-40">
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={pie} dataKey="value" innerRadius={46} outerRadius={70} paddingAngle={3} stroke="none">
                      {pie.map((e) => <Cell key={e.name} fill={e.color} />)}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <ul className="flex-1 space-y-2">
                {pie.map((e) => (
                  <li key={e.name} className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-2 text-slate-600"><span className="h-2.5 w-2.5 rounded-full" style={{ background: e.color }} />{e.name}</span>
                    <b className="text-slate-800">{e.value}</b>
                  </li>
                ))}
              </ul>
            </div>
          </Card>
          <Card title="Risque du jour par zone" subtitle="Estimé par le modèle (météo, engins, organisation)">
            <div className="space-y-3">
              {site.zones.filter((z) => z.score != null).map((z) => {
                const r = riskLevel(z.score);
                return (
                  <div key={z.id}>
                    <div className="flex justify-between text-sm"><span className="text-slate-700">{z.nom}</span><span className="font-semibold" style={{ color: r.color }}>{Math.round(z.score!)}/100 · {r.label}</span></div>
                    <div className="mt-1.5 h-2 rounded-full bg-slate-100"><div className="h-full rounded-full" style={{ width: `${z.score}%`, background: r.color }} /></div>
                  </div>
                );
              })}
              {w?.available && w.today && w.today.rafales >= 40 && (
                <div className="flex items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-800"><Wind size={16} />Rafales à {Math.round(w.today.rafales)} km/h : vérifier le seuil de la grue.</div>
              )}
            </div>
          </Card>
        </div>
      </div>

      <Card className="mt-5" title="Alertes urgentes" subtitle="Ce que la caméra, le drone et la météo signalent"
        actions={<Link to="/alertes" className="text-sm font-semibold text-brand-600 hover:underline">Toutes les alertes</Link>}>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {urgent.slice(0, 6).map((a) => (
            <Link to={a.point ? `/point/${a.point}` : "/alertes"} key={a.id} className="rounded-xl border border-slate-200 p-3 hover:border-slate-300 hover:bg-slate-50">
              <div className="flex items-center justify-between"><LevelBadge niveau={a.niveau} /><span className="text-xs text-slate-400">{ago(a.date)}</span></div>
              <div className="mt-1.5 font-semibold text-slate-900">{a.titre}</div>
              <div className="text-sm text-slate-500">{a.lieu}</div>
            </Link>
          ))}
        </div>
      </Card>
    </div>
  );
}
