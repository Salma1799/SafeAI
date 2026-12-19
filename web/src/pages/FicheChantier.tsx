import clsx from "clsx";
import { Building2, Plus, Save, Sparkles } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { Card, PageHeader, Skeleton } from "../components/ui";
import { api, type FicheInput } from "../lib/api";
import { useApp } from "../lib/store";

const PHASES = [
  { id: "gros_oeuvre", label: "Gros œuvre", sub: "dalles, voiles, coffrage" },
  { id: "levage_grue", label: "Levage", sub: "grue à tour ou mobile" },
  { id: "fouilles", label: "Fouilles", sub: "terrassement, sous-sol" },
];
const REGIONS = [["casablanca", "Casablanca"], ["bouskoura", "Bouskoura"], ["rabat", "Rabat"], ["tanger", "Tanger"]];
const EMPTY: FicheInput = {
  nom: "", ville: "Casablanca", region: "casablanca", adresse: "", nb_etages: 4, effectif: 30, nb_sous_traitants: 2,
  phases: ["gros_oeuvre"], echafaudages: true, tremies: true, profondeur_fouille: 0, travaux_electriques: true,
  travail_nuit: false, saison_ete: false, nouveaux_ouvriers: 0, type_chantier: "immeuble", nb_engins: 1, quasi_accidents_7j: 0,
  taux_non_conformite: 10,
};
const TYPES = [["immeuble", "Immeuble"], ["villa", "Villa"], ["route", "Route"], ["parking", "Parking / sous-sol"]];

function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return <label className="block text-sm font-semibold text-slate-700">{label}{children}{hint && <span className="mt-1 block text-xs font-normal text-slate-400">{hint}</span>}</label>;
}
function Num({ v, on, min = 0, max = 999, step = 1 }: { v: number; on: (n: number) => void; min?: number; max?: number; step?: number }) {
  return <input type="number" className="mt-1.5 w-full" value={v} min={min} max={max} step={step} onChange={(e) => on(+e.target.value)} />;
}
function Toggle({ v, on, label }: { v: boolean; on: (b: boolean) => void; label: string }) {
  return (
    <button type="button" onClick={() => on(!v)} className={clsx("flex items-center justify-between rounded-xl border px-3 py-2.5 text-left text-sm", v ? "border-night-300 bg-night-50 text-night-800" : "border-slate-200 bg-white text-slate-600")}>
      {label}<span className={clsx("ml-3 h-5 w-9 rounded-full p-0.5 transition", v ? "bg-night-600" : "bg-slate-300")}><span className={clsx("block h-4 w-4 rounded-full bg-white transition", v && "translate-x-4")} /></span>
    </button>
  );
}

export default function FicheChantier() {
  const { site, siteId, setSiteId, refresh, reloadSites } = useApp();
  const nav = useNavigate();
  const [mode, setMode] = useState<"edit" | "new">("edit");
  const [f, setF] = useState<FicheInput | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  useEffect(() => {
    if (mode === "new") { setF({ ...EMPTY }); return; }
    if (!site) return;
    const s = site.fiche_saisie;
    setF({ ...EMPTY, ...s, ville: site.ville, adresse: site.adresse, region: site.region, nom: site.nom, phases: [...s.phases] });
  }, [site, mode]);
  if (!f) return <Skeleton className="h-[70vh]" />;
  const set = <K extends keyof FicheInput>(k: K, v: FicheInput[K]) => setF({ ...f, [k]: v });
  const hasFouille = f.phases.includes("fouilles");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(""); setMsg("");
    const t0 = performance.now();
    try {
      if (mode === "new") {
        const { id } = await api.createSite(f);
        await reloadSites();
        setSiteId(id);
        setMode("edit");
        nav("/prevention");
      } else {
        await api.updateFiche(siteId, f);
        await Promise.all([refresh(), reloadSites()]);
        const p = await api.plan(siteId);
        setMsg(`Fiche enregistrée · ${p.possibles} mesures possibles, ${p.du_jour.length} à faire aujourd'hui · plan recalculé en ${Math.round(performance.now() - t0)} ms`);
      }
    } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
  };

  return (
    <div>
      <PageHeader title="Fiche du chantier" subtitle="Ce que SafeAI doit savoir pour choisir les bonnes mesures : quelques minutes à remplir, le plan est prêt aussitôt"
        actions={
          <div className="flex rounded-xl border border-slate-200 bg-white p-0.5">
            <button onClick={() => setMode("edit")} className={clsx("rounded-lg px-3 py-1.5 text-sm font-semibold", mode === "edit" ? "bg-night-900 text-white" : "text-slate-600")}><Building2 size={15} className="mr-1 inline" />{site?.nom ?? "Chantier"}</button>
            <button onClick={() => setMode("new")} className={clsx("rounded-lg px-3 py-1.5 text-sm font-semibold", mode === "new" ? "bg-night-900 text-white" : "text-slate-600")}><Plus size={15} className="mr-1 inline" />Nouveau chantier</button>
          </div>
        } />
      <form onSubmit={submit} className="grid grid-cols-1 gap-5 xl:grid-cols-[1.3fr_1fr]">
        <div className="grid content-start gap-5">
          <Card title="Le chantier">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <Field label="Nom"><input required minLength={2} className="mt-1.5 w-full" value={f.nom} onChange={(e) => set("nom", e.target.value)} placeholder="Résidence Al Amal" /></Field>
              <Field label="Adresse"><input className="mt-1.5 w-full" value={f.adresse} onChange={(e) => set("adresse", e.target.value)} placeholder="Hay Hassani" /></Field>
              <Field label="Ville"><input className="mt-1.5 w-full" value={f.ville} onChange={(e) => set("ville", e.target.value)} /></Field>
              <Field label="Type de chantier"><select className="mt-1.5 w-full" value={f.type_chantier} onChange={(e) => set("type_chantier", e.target.value)}>{TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></Field>
              <Field label="Région météo" hint="Pour la chaleur et le vent du jour"><select className="mt-1.5 w-full" value={f.region} onChange={(e) => set("region", e.target.value)}>{REGIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></Field>
            </div>
          </Card>
          <Card title="Les travaux" subtitle="Cochez tout ce qui se fait en ce moment">
            <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
              {PHASES.map((p) => {
                const on = f.phases.includes(p.id);
                return (
                  <button type="button" key={p.id} onClick={() => set("phases", on ? f.phases.filter((x) => x !== p.id) : [...f.phases, p.id])}
                    className={clsx("rounded-xl border-2 p-3 text-left transition", on ? "border-brand-400 bg-brand-50/60" : "border-slate-200 bg-white hover:border-slate-300")}>
                    <div className="font-semibold text-slate-900">{p.label}</div><div className="text-xs text-slate-500">{p.sub}</div>
                  </button>
                );
              })}
            </div>
            <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-3">
              <Field label="Étages (R+)"><Num v={f.nb_etages} on={(n) => set("nb_etages", n)} max={60} /></Field>
              <Field label="Engins"><Num v={f.nb_engins} on={(n) => set("nb_engins", n)} max={100} /></Field>
              {hasFouille && <Field label="Profondeur de fouille (m)"><Num v={f.profondeur_fouille} on={(n) => set("profondeur_fouille", n)} max={40} step={0.1} /></Field>}
            </div>
            <div className="mt-4 grid grid-cols-1 gap-2 md:grid-cols-2">
              <Toggle v={f.echafaudages} on={(b) => set("echafaudages", b)} label="Échafaudages" />
              <Toggle v={f.tremies} on={(b) => set("tremies", b)} label="Trémies (trous dans les dalles)" />
              <Toggle v={f.travaux_electriques} on={(b) => set("travaux_electriques", b)} label="Travaux électriques" />
              <Toggle v={f.travail_nuit} on={(b) => set("travail_nuit", b)} label="Travail de nuit" />
              <Toggle v={f.saison_ete} on={(b) => set("saison_ete", b)} label="Travail en été" />
            </div>
          </Card>
        </div>
        <div className="grid content-start gap-5">
          <Card title="Les équipes">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <Field label="Ouvriers sur le chantier"><Num v={f.effectif} on={(n) => set("effectif", n)} min={1} max={2000} /></Field>
              <Field label="Sous-traitants"><Num v={f.nb_sous_traitants} on={(n) => set("nb_sous_traitants", n)} max={50} /></Field>
              <Field label="Nouveaux ouvriers cette semaine" hint="Accueil sécurité et EPI dès le premier jour"><Num v={f.nouveaux_ouvriers} on={(n) => set("nouveaux_ouvriers", n)} max={500} /></Field>
            </div>
          </Card>
          <Card title="L'historique récent" subtitle="Ce qui fait monter la probabilité dans le modèle">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <Field label="Presque-accidents (7 jours)"><Num v={f.quasi_accidents_7j} on={(n) => set("quasi_accidents_7j", n)} max={100} /></Field>
              <Field label="Non-conformités (%)" hint="Écarts relevés au dernier audit"><Num v={f.taux_non_conformite} on={(n) => set("taux_non_conformite", n)} max={100} /></Field>
            </div>
          </Card>
          <div className="card p-5">
            <div className="flex items-start gap-3">
              <Sparkles size={20} className="mt-0.5 text-brand-500" />
              <p className="text-sm text-slate-600"><b>Si le chantier a ceci, alors ces mesures</b> : les règles (sans IA) gardent les mesures qui s'appliquent, chacune avec son origine. Le modèle aide seulement à classer : urgent et peu coûteux d'abord, protection collective avant l'EPI. Les mesures obligatoires restent toujours dans le plan.</p>
            </div>
            {err && <div className="mt-3 rounded-lg bg-red-50 p-2.5 text-sm text-red-700">{err}</div>}
            {msg && <div className="mt-3 rounded-lg bg-emerald-50 p-2.5 text-sm text-emerald-800">{msg}</div>}
            <button disabled={busy || f.phases.length === 0} className="btn-primary mt-4 w-full py-2.5">
              {mode === "new" ? <><Plus size={16} />Créer le chantier et son plan</> : <><Save size={16} />Enregistrer et recalculer le plan</>}
            </button>
            {f.phases.length === 0 && <p className="mt-2 text-xs text-red-600">Choisissez au moins un type de travaux.</p>}
          </div>
        </div>
      </form>
    </div>
  );
}
