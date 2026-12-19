import clsx from "clsx";
import { CloudSun, HardHat, MapPin, Volume2, VolumeX } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { LevelBadge, PageHeader } from "../components/ui";
import { api, type Alert } from "../lib/api";
import { KIND_LABEL, ago } from "../lib/status";
import { useApp } from "../lib/store";
import { speak } from "../lib/voice";

const TABS: { key: string; label: string; test: (a: Alert) => boolean }[] = [
  { key: "all", label: "Toutes", test: () => true },
  { key: "unread", label: "Non lues", test: (a) => !a.lu },
  { key: "urgent", label: "Urgentes", test: (a) => a.niveau === "urgent" },
  { key: "hauteur", label: "Chutes de hauteur", test: (a) => ["tremie", "rive", "echafaudage"].includes(a.type) },
  { key: "levage", label: "Levage et engins", test: (a) => ["levage", "circulation", "fouille"].includes(a.type) },
  { key: "epi", label: "EPI", test: (a) => a.type === "epi" },
  { key: "pa", label: "Presque-accidents", test: (a) => a.type === "presque_accident" },
  { key: "meteo", label: "Météo", test: (a) => a.type === "meteo" },
];

function TypeIcon({ t }: { t: string }) {
  if (t === "meteo") return <CloudSun size={18} />;
  if (t === "epi") return <HardHat size={18} />;
  return <MapPin size={18} />;
}

export default function Alerts() {
  const { alerts, refresh, siteId, voice, setVoice } = useApp();
  const [tab, setTab] = useState("all");
  const nav = useNavigate();
  const shown = alerts.filter(TABS.find((t) => t.key === tab)!.test);
  return (
    <div>
      <PageHeader title="Alertes" subtitle="Ce qui demande une action, du plus urgent au moins urgent"
        actions={<>
          <button onClick={() => setVoice(!voice)} className={clsx("btn rounded-full border", voice ? "border-emerald-300 bg-emerald-50 text-emerald-800" : "border-slate-300 bg-white text-slate-700")}>{voice ? <Volume2 size={16} /> : <VolumeX size={16} />}{voice ? "Voix activée" : "Activer la voix"}</button>
          <button onClick={async () => { await api.readAll(siteId); refresh(); }} className="btn-ghost">Tout marquer comme lu</button>
        </>} />
      <div className="mb-4 flex flex-wrap gap-2">
        {TABS.map((t) => (
          <button key={t.key} onClick={() => setTab(t.key)}
            className={clsx("rounded-full border px-3.5 py-1.5 text-sm font-semibold", tab === t.key ? "border-night-900 bg-night-900 text-white" : "border-slate-200 bg-white text-slate-600 hover:border-slate-300")}>
            {t.label} <span className="ml-1 opacity-60">{alerts.filter(t.test).length}</span>
          </button>
        ))}
      </div>
      <div className="space-y-3">
        {shown.length === 0 && <div className="card p-8 text-center text-slate-500">Aucune alerte dans cette catégorie.</div>}
        {shown.map((a) => {
          const tone = a.niveau === "urgent" ? "#d92d20" : a.niveau === "attention" ? "#e0a400" : "#7a5af8";
          return (
            <div key={a.id} className={clsx("card flex gap-4 border-l-4 p-4", a.lu && "opacity-70")} style={{ borderLeftColor: tone }}>
              <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl" style={{ background: tone + "1a", color: tone }}><TypeIcon t={a.type} /></span>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <LevelBadge niveau={a.niveau} />
                  <span className="chip bg-slate-100 text-slate-600">{KIND_LABEL[a.type] ?? a.type}</span>
                  {!a.lu && <span className="chip bg-emerald-50 text-emerald-700">Nouvelle</span>}
                  <span className="ml-auto text-xs text-slate-400">{ago(a.date)} · {a.source}</span>
                </div>
                <div className="mt-1.5 font-display text-[1.05rem] font-bold text-slate-900">{a.titre}</div>
                <p className="text-[0.93rem] text-slate-600">{a.texte}</p>
                <p className="mt-1 text-[0.93rem] font-medium text-slate-800">→ {a.conseil}</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {a.point != null && <button onClick={async () => { await api.readAlert(a.id); refresh(); nav(`/point/${a.point}`); }} className="btn-dark py-1.5">Voir le point</button>}
                  <button onClick={() => speak(`${a.titre}. ${a.conseil}`)} className="btn-ghost py-1.5"><Volume2 size={16} />Écouter</button>
                  {!a.lu && <button onClick={async () => { await api.readAlert(a.id); refresh(); }} className="btn-ghost py-1.5">Marquer comme lue</button>}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
