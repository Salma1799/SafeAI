import { Copy, Plus, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Card, PageHeader, StatCard } from "../components/ui";
import { api, type Device } from "../lib/api";
import { ZONE_LABEL, ago } from "../lib/status";
import { useApp } from "../lib/store";

const TYPES: Record<string, { label: string; icon: string }> = {
  camera: { label: "Caméra fixe", icon: "📹" }, drone: { label: "Drone", icon: "🛸" },
  phone: { label: "Téléphone du chef", icon: "📱" }, wind: { label: "Anémomètre", icon: "🌬️" },
};

export default function Devices() {
  const { siteId, site } = useApp();
  const [list, setList] = useState<Device[]>([]);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ id: "", type: "camera", zone: "general" });
  const [key, setKey] = useState<{ id: string; key: string } | null>(null);
  const [err, setErr] = useState("");
  const load = () => api.devices(siteId).then(setList);
  useEffect(() => { load().catch(() => undefined); }, [siteId]); // eslint-disable-line react-hooks/exhaustive-deps
  const on = list.filter((d) => d.online).length;

  return (
    <div>
      <PageHeader title="Appareils" subtitle="Les appareils qui envoient des images et des mesures à SafeAI"
        actions={<button onClick={() => { setOpen(true); setKey(null); setErr(""); }} className="btn-primary"><Plus size={16} />Ajouter un appareil</button>} />
      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="En ligne" value={on} unit={`/ ${list.length}`} icon={<span>📡</span>} tone="#2e9d46" pct={list.length ? (100 * on) / list.length : 0} sub="mesure reçue il y a moins de 30 min" />
        {Object.entries(TYPES).map(([k, t]) => (
          <StatCard key={k} label={t.label} value={list.filter((d) => d.type === k).length} icon={<span>{t.icon}</span>} tone="#2f528a" />
        )).slice(0, 3)}
      </div>
      <Card className="mt-5" pad={false}>
        <div className="overflow-x-auto"><table className="w-full text-left text-[0.93rem]">
          <thead className="border-b border-slate-100 text-xs uppercase tracking-wide text-slate-500">
            <tr><th className="px-5 py-3">Appareil</th><th className="px-5 py-3">Type</th><th className="px-5 py-3">Zone surveillée</th><th className="px-5 py-3">État</th><th className="px-5 py-3">Dernière donnée</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {list.map((d) => (
              <tr key={d.id} className="hover:bg-slate-50">
                <td className="px-5 py-3"><div className="flex items-center gap-3"><span className="grid h-9 w-9 place-items-center rounded-xl bg-night-50 text-lg">{TYPES[d.type]?.icon ?? "📷"}</span><div><div className="font-semibold text-slate-900">{d.id}</div><div className="text-xs text-slate-500">{d.label}</div></div></div></td>
                <td className="px-5 py-3 text-slate-600">{TYPES[d.type]?.label ?? d.type}</td>
                <td className="px-5 py-3 text-slate-600">{ZONE_LABEL[d.zone] ?? d.zone}</td>
                <td className="px-5 py-3">{d.online ? <span className="chip bg-emerald-50 text-emerald-700">● en ligne</span> : <span className="chip bg-slate-100 text-slate-500">● hors ligne</span>}</td>
                <td className="px-5 py-3 text-slate-500">{d.seen > 5000 ? "jamais" : ago(d.last_seen)}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      </Card>

      {open && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-night-950/40 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-lift">
            <div className="flex items-center justify-between"><h2>Ajouter un appareil</h2><button onClick={() => setOpen(false)} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"><X size={18} /></button></div>
            {!key ? (
              <form className="mt-4 space-y-3" onSubmit={async (e) => {
                e.preventDefault(); setErr("");
                try { setKey(await api.addDevice(siteId, form)); load(); } catch (x) { setErr((x as Error).message); }
              }}>
                <label className="block text-sm font-semibold text-slate-700">Identifiant<input className="mt-1 w-full" placeholder="CAM_FOUILLE" value={form.id} onChange={(e) => setForm({ ...form, id: e.target.value })} /></label>
                <label className="block text-sm font-semibold text-slate-700">Type<select className="mt-1 w-full" value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>{Object.entries(TYPES).map(([k, t]) => <option key={k} value={k}>{t.label}</option>)}</select></label>
                <label className="block text-sm font-semibold text-slate-700">Zone surveillée<select className="mt-1 w-full" value={form.zone} onChange={(e) => setForm({ ...form, zone: e.target.value })}>{site?.zones.map((z) => <option key={z.id} value={z.id}>{z.nom}</option>)}</select></label>
                {err && <div className="rounded-lg bg-red-50 p-2 text-sm text-red-700">{err}</div>}
                <button className="btn-primary w-full">Créer l'appareil et sa clé</button>
              </form>
            ) : (
              <div className="mt-4 space-y-3">
                <p className="text-sm text-slate-600"><b>{key.id}</b> est ajouté. Copiez sa clé maintenant : elle n'est affichée qu'une seule fois.</p>
                <div className="flex items-center gap-2 rounded-xl bg-slate-900 p-3 font-mono text-sm text-emerald-300">
                  <span className="flex-1 break-all">{key.key}</span>
                  <button onClick={() => navigator.clipboard?.writeText(key.key)} className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10"><Copy size={16} /></button>
                </div>
                <p className="text-xs text-slate-500">La clé est un mot de passe : ne la publiez pas. Elle est saisie dans l'appareil avec l'adresse du serveur et l'identifiant.</p>
                <button onClick={() => setOpen(false)} className="btn-dark w-full">Terminé</button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
