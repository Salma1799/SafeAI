import clsx from "clsx";
import { CheckCircle2, Plus, Search, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Card, Empty, PageHeader, Skeleton, StatCard } from "../components/ui";
import { api, type NearMiss } from "../lib/api";
import { NM_STATUT, ZONE_LABEL, fmtDate } from "../lib/status";
import { useApp } from "../lib/store";

const CATEGORIES = ["Chute de hauteur", "Chute d'objet", "Charge en mouvement", "Engin", "Électrique", "Éboulement", "EPI manquant", "Autre"];
const GRAVITE = ["", "Faible", "Moyenne", "Grave", "Très grave"];
const STEPS: NearMiss["statut"][] = ["signale", "analyse", "traite"];

function NewForm({ onDone, zones }: { onDone: () => void; zones: string[] }) {
  const { siteId } = useApp();
  const [f, setF] = useState({ zone: zones[0] ?? "general", categorie: CATEGORIES[0], description: "", gravite: 3, source: "Chef de chantier", mesure: "" });
  const [err, setErr] = useState("");
  return (
    <form className="grid gap-3" onSubmit={async (e) => {
      e.preventDefault(); setErr("");
      try { await api.addNearMiss(siteId, f); onDone(); } catch (x) { setErr((x as Error).message); }
    }}>
      <div className="grid grid-cols-2 gap-3">
        <label className="text-sm font-semibold text-slate-700">Zone<select className="mt-1 w-full" value={f.zone} onChange={(e) => setF({ ...f, zone: e.target.value })}>{zones.map((z) => <option key={z} value={z}>{ZONE_LABEL[z] ?? z}</option>)}</select></label>
        <label className="text-sm font-semibold text-slate-700">Type<select className="mt-1 w-full" value={f.categorie} onChange={(e) => setF({ ...f, categorie: e.target.value })}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select></label>
      </div>
      <label className="text-sm font-semibold text-slate-700">Ce qui a failli arriver<textarea required minLength={5} rows={3} className="mt-1 w-full" value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} placeholder="Ex. : un ouvrier est passé sous la charge de la grue" /></label>
      <div className="grid grid-cols-2 gap-3">
        <label className="text-sm font-semibold text-slate-700">Gravité possible<select className="mt-1 w-full" value={f.gravite} onChange={(e) => setF({ ...f, gravite: +e.target.value })}>{[1, 2, 3, 4].map((g) => <option key={g} value={g}>{GRAVITE[g]}</option>)}</select></label>
        <label className="text-sm font-semibold text-slate-700">Signalé par<input className="mt-1 w-full" value={f.source} onChange={(e) => setF({ ...f, source: e.target.value })} /></label>
      </div>
      <p className="text-xs text-slate-500">Pas de nom d'ouvrier : on cherche la cause, pas un coupable.</p>
      {err && <div className="rounded-lg bg-red-50 p-2 text-sm text-red-700">{err}</div>}
      <button className="btn-primary"><Plus size={16} />Signaler</button>
    </form>
  );
}

function Detail({ n, onChange, onClose }: { n: NearMiss; onChange: () => void; onClose: () => void }) {
  const [cause, setCause] = useState(n.cause);
  const [action, setAction] = useState(n.action);
  useEffect(() => { setCause(n.cause); setAction(n.action); }, [n]);
  const save = async (statut?: NearMiss["statut"]) => { await api.updateNearMiss(n.id, { cause, action, ...(statut ? { statut } : {}) }); onChange(); };
  return (
    <Card title={`#${n.id} · ${n.categorie}`} subtitle={`${fmtDate(n.date)} · ${ZONE_LABEL[n.zone] ?? n.zone} · ${n.source}`}
      actions={<button onClick={onClose} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100" aria-label="Fermer"><X size={18} /></button>}>
      <p className="text-slate-800">{n.description}</p>
      <div className="mt-4 flex items-center gap-1">
        {STEPS.map((s, i) => (
          <div key={s} className="flex flex-1 items-center gap-1">
            <div className={clsx("h-1.5 flex-1 rounded-full", STEPS.indexOf(n.statut) >= i ? "bg-night-600" : "bg-slate-200")} />
            <span className={clsx("text-xs", n.statut === s ? "font-bold text-night-700" : "text-slate-400")}>{NM_STATUT[s].label}</span>
          </div>
        ))}
      </div>
      <label className="mt-4 block text-sm font-semibold text-slate-700">Cause<textarea rows={2} className="mt-1 w-full" value={cause} onChange={(e) => setCause(e.target.value)} placeholder="Pourquoi c'est arrivé ?" /></label>
      <label className="mt-3 block text-sm font-semibold text-slate-700">Action décidée<textarea rows={2} className="mt-1 w-full" value={action} onChange={(e) => setAction(e.target.value)} placeholder="Qu'est-ce qu'on change ?" /></label>
      <div className="mt-3 flex flex-wrap gap-2">
        <button onClick={() => save()} className="btn-ghost py-1.5">Enregistrer</button>
        {n.statut === "signale" && <button onClick={() => save("analyse")} className="btn-dark py-1.5">Passer en analyse</button>}
        {n.statut !== "traite" && <button onClick={() => save("traite")} disabled={!action.trim()} className="btn-primary py-1.5"><CheckCircle2 size={15} />Marquer traité</button>}
        {n.statut === "traite" && <button onClick={() => save("analyse")} className="btn-ghost py-1.5">Rouvrir</button>}
      </div>
      {n.traite_le && <p className="mt-2 text-xs text-emerald-700">Traité le {fmtDate(n.traite_le)}</p>}
    </Card>
  );
}

export default function NearMisses() {
  const { siteId, site, refresh } = useApp();
  const [list, setList] = useState<NearMiss[] | null>(null);
  const [sel, setSel] = useState<number | null>(null);
  const [adding, setAdding] = useState(false);
  const [q, setQ] = useState("");
  const [filtre, setFiltre] = useState<string>("tous");
  const load = () => api.nearMisses(siteId).then(setList);
  useEffect(() => { setList(null); setSel(null); load().catch(() => undefined); }, [siteId]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!list || !site) return <Skeleton className="h-[70vh]" />;
  const shown = list.filter((n) => (filtre === "tous" || n.statut === filtre) && (n.description + n.categorie).toLowerCase().includes(q.toLowerCase()));
  const current = list.find((n) => n.id === sel);
  const traites = list.filter((n) => n.statut === "traite").length;
  const after = async () => { await load(); refresh(); };

  return (
    <div>
      <PageHeader title="Presque-accidents" subtitle="Ce qui a failli arriver : chaque signalement est analysé et traité avant qu'il ne devienne un accident"
        actions={<button onClick={() => { setAdding(true); setSel(null); }} className="btn-primary"><Plus size={16} />Signaler un presque-accident</button>} />
      <div className="mb-5 grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="Signalés" value={list.length} icon={<Plus size={18} />} tone="#2f528a" sub="sur ce chantier" />
        <StatCard label="À analyser" value={list.filter((n) => n.statut === "signale").length} icon={<Search size={18} />} tone="#d92d20" sub="cause pas encore trouvée" />
        <StatCard label="En analyse" value={list.filter((n) => n.statut === "analyse").length} icon={<Search size={18} />} tone="#c98a00" sub="action à décider" />
        <StatCard label="Traités" value={traites} unit={`/ ${list.length}`} icon={<CheckCircle2 size={18} />} tone="#2e9d46" pct={list.length ? (100 * traites) / list.length : 0} />
      </div>
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1.4fr_1fr]">
        <Card pad={false} title="Registre" actions={
          <div className="flex gap-2">
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Rechercher" className="w-40 py-1.5 text-sm" />
            <select value={filtre} onChange={(e) => setFiltre(e.target.value)} className="py-1.5 text-sm">
              <option value="tous">Tous</option>{STEPS.map((s) => <option key={s} value={s}>{NM_STATUT[s].label}</option>)}
            </select>
          </div>}>
          <div className="p-3">
            {shown.length === 0 ? <Empty>Aucun presque-accident.</Empty> : (
              <ul className="divide-y divide-slate-100">
                {shown.map((n) => (
                  <li key={n.id}>
                    <button onClick={() => { setSel(n.id); setAdding(false); }} className={clsx("flex w-full items-start gap-3 rounded-xl px-3 py-3 text-left hover:bg-slate-50", sel === n.id && "bg-night-50/60")}>
                      <span className={clsx("mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full", n.gravite >= 4 ? "bg-red-500" : n.gravite === 3 ? "bg-amber-500" : "bg-slate-300")} title={GRAVITE[n.gravite]} />
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-slate-900">{n.categorie}</span>
                          <span className={clsx("chip", NM_STATUT[n.statut].cls)}>{NM_STATUT[n.statut].label}</span>
                        </div>
                        <p className="truncate text-sm text-slate-600">{n.description}</p>
                        <div className="text-xs text-slate-400">{fmtDate(n.date)} · {ZONE_LABEL[n.zone] ?? n.zone} · {n.source}</div>
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Card>
        <div>
          {adding ? <Card title="Nouveau signalement" actions={<button onClick={() => setAdding(false)} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100" aria-label="Fermer"><X size={18} /></button>}>
            <NewForm zones={site.zones.map((z) => z.id)} onDone={() => { setAdding(false); after(); }} />
          </Card> : current ? <Detail n={current} onChange={after} onClose={() => setSel(null)} /> : (
            <Card title="Pourquoi les presque-accidents ?">
              <p className="text-sm text-slate-600">Pour un accident grave, il y a beaucoup de presque-accidents avant. Les traiter, c'est corriger le danger <b>avant</b> qu'il blesse quelqu'un. Ils font aussi monter la probabilité des risques dans le plan de prévention.</p>
              <p className="mt-3 text-sm text-slate-600">Cliquez sur un signalement pour noter la cause et l'action, ou signalez-en un nouveau.</p>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
