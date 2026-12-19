import { CloudRain, Thermometer, Wind } from "lucide-react";
import { useEffect, useState } from "react";
import { Area, AreaChart, CartesianGrid, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, Empty, PageHeader, Skeleton, StatCard } from "../components/ui";
import { api, type Weather } from "../lib/api";
import { useApp } from "../lib/store";

const JOUR = ["Dim", "Lun", "Mar", "Mer", "Jeu", "Ven", "Sam"];
const GRUE_SEUIL = 50;

export default function WeatherPage() {
  const { siteId, site } = useApp();
  const [w, setW] = useState<Weather | null>(null);
  useEffect(() => { setW(null); api.weather(siteId).then(setW).catch(() => setW({ available: false })); }, [siteId]);
  if (!w || !site) return <Skeleton className="h-96" />;
  if (!w.available || !w.today) {
    return (<div><PageHeader title="Météo & vent" subtitle={site.ville} /><Empty>La météo Open-Meteo n'a pas répondu. Vérifiez la connexion Internet du PC du chantier.</Empty></div>);
  }
  const t = w.today;
  return (
    <div>
      <PageHeader title="Météo & vent" subtitle={`${site.nom} · ${site.ville} · source : ${w.source}`} />
      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="Aujourd'hui" value={`${Math.round(t.temp_max)}°`} unit={t.icon} sub={`${t.label} · min ${Math.round(t.temp_min)}°`} icon={<Thermometer size={19} />} tone="#c98a00" />
        <StatCard label="Rafales max" value={Math.round(t.rafales)} unit="km/h" sub={`seuil d'arrêt de la grue : ${GRUE_SEUIL} km/h`} icon={<Wind size={19} />} tone={t.rafales >= GRUE_SEUIL ? "#d92d20" : "#2f528a"} pct={(100 * t.rafales) / 90} />
        <StatCard label="Risque de pluie" value={Math.round(t.pluie_proba)} unit="%" sub="sols glissants, fouilles" icon={<CloudRain size={19} />} tone="#2f528a" pct={t.pluie_proba} />
        <StatCard label="Effet sur le plan" value={w.alerts?.length ?? 0} unit="alerte(s)" sub={w.alerts?.[0]?.titre ?? "Conditions normales"} icon={<Wind size={19} />} tone="#e30613" />
      </div>
      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-[1.6fr_1fr]">
        <Card title="Aujourd'hui, heure par heure" subtitle="Température et rafales · la ligne rouge est le seuil d'arrêt de la grue">
          <div className="h-72">
            <ResponsiveContainer>
              <AreaChart data={w.hours} margin={{ top: 10, right: 10, left: -18, bottom: 0 }}>
                <defs><linearGradient id="g" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#2f528a" stopOpacity={0.3} /><stop offset="1" stopColor="#2f528a" stopOpacity={0} /></linearGradient></defs>
                <CartesianGrid stroke="#eef1f5" vertical={false} />
                <XAxis dataKey="heure" tick={{ fontSize: 11 }} interval={2} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <ReferenceLine y={GRUE_SEUIL} stroke="#d92d20" strokeDasharray="5 4" label={{ value: "Grue à l'arrêt", fontSize: 11, fill: "#d92d20", position: "insideTopRight" }} />
                <Area type="monotone" dataKey="rafales" name="Rafales (km/h)" stroke="#2f528a" fill="url(#g)" strokeWidth={2} />
                <Line type="monotone" dataKey="temp" name="Température (°C)" stroke="#f5a700" strokeWidth={2.5} dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title="Ce que ça change sur le chantier">
          <ul className="space-y-3 text-sm">
            {(w.alerts ?? []).map((a, i) => (
              <li key={i} className="rounded-xl bg-amber-50 p-3 text-amber-900"><b>{a.titre}</b><br />{a.texte}</li>
            ))}
            {(!w.alerts || w.alerts.length === 0) && <li className="rounded-xl bg-emerald-50 p-3 text-emerald-800">Pas de condition météo particulière aujourd'hui.</li>}
            <li className="rounded-xl bg-slate-50 p-3 text-slate-700">La température et les rafales du jour sont reprises dans la fiche du chantier : le plan de prévention et le risque par zone s'adaptent tout seuls.</li>
          </ul>
        </Card>
      </div>
      <Card className="mt-5" title="Les 7 prochains jours" subtitle="Pour planifier les levages et les coulages">
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-7">
          {w.days?.map((d) => {
            const dt = new Date(d.date);
            const windy = d.rafales >= GRUE_SEUIL;
            return (
              <div key={d.date} className={`rounded-2xl border p-3 text-center ${windy ? "border-red-200 bg-red-50" : "border-slate-200 bg-white"}`}>
                <div className="text-sm font-semibold text-slate-600">{JOUR[dt.getDay()]} {dt.getDate()}</div>
                <div className="my-1 text-3xl">{d.icon}</div>
                <div className="font-display text-lg font-bold">{Math.round(d.tmax)}° <span className="text-sm font-medium text-slate-400">{Math.round(d.tmin)}°</span></div>
                <div className={`text-xs ${windy ? "font-semibold text-red-700" : "text-slate-500"}`}>💨 {Math.round(d.rafales)} km/h</div>
                <div className="text-xs text-slate-500">💧 {Math.round(d.pluie)} %</div>
              </div>
            );
          })}
        </div>
      </Card>
    </div>
  );
}
