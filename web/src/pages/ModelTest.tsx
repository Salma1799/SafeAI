import clsx from "clsx";
import { CheckCircle2, FlaskConical, Scale, ShieldAlert, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, PageHeader, Skeleton } from "../components/ui";
import { api, type ModelTest as MT, type Risques } from "../lib/api";
import { ZONE_LABEL } from "../lib/status";
import { useApp } from "../lib/store";

const FACTEURS: Record<string, string> = {
  heures_poste: "Heures de poste cumulées", nb_engins: "Engins en circulation", nb_quasi_accidents_7j: "Presque-accidents (7 j)",
  taux_non_conformite_paq: "Non-conformités", temp_c: "Température", vent_kmh: "Vent", nb_sous_traitants: "Sous-traitants",
  heure: "Heure de la journée", zone: "Zone", region: "Ville",
};

function Row({ label, m, b, better }: { label: string; m: React.ReactNode; b: React.ReactNode; better: "m" | "b" | null }) {
  return (
    <tr className="border-b border-slate-100">
      <td className="py-2.5 pr-4 text-slate-600">{label}</td>
      <td className={clsx("py-2.5 pr-4 text-right font-semibold", better === "m" ? "text-emerald-700" : "text-slate-800")}>{m}</td>
      <td className={clsx("py-2.5 text-right font-semibold", better === "b" ? "text-emerald-700" : "text-slate-800")}>{b}</td>
    </tr>
  );
}

export default function ModelTest() {
  const { siteId, site } = useApp();
  const [t, setT] = useState<MT | null>(null);
  const [rq, setRq] = useState<Risques | null>(null);
  useEffect(() => { api.modelTest().then(setT).catch(() => undefined); }, []);
  useEffect(() => { setRq(null); api.risques(siteId).then(setRq).catch(() => undefined); }, [siteId]);
  if (!t) return <div className="grid gap-4"><Skeleton className="h-24" /><Skeleton className="h-80" /></div>;
  const { modele: m, base_simple: b } = t;
  const folds = t.folds.map((f) => ({ ...f, nom: `Groupe ${f.groupe}` }));

  return (
    <div>
      <PageHeader title="Test du modèle de prédiction"
        subtitle={`Testé sur des chantiers jamais vus, comparé à une base simple · ${t.donnees.chantiers} chantiers ${t.donnees.simulees ? "simulés" : ""}, ${t.donnees.incidents} incidents, ${t.donnees.groupes_de_test} groupes de test`} />

      <div className={clsx("mb-5 flex items-start gap-3 rounded-2xl border-2 p-4", t.verdict.garder_le_modele ? "border-emerald-300 bg-emerald-50" : "border-amber-300 bg-amber-50")}>
        {t.verdict.garder_le_modele ? <CheckCircle2 className="mt-0.5 shrink-0 text-emerald-600" /> : <Scale className="mt-0.5 shrink-0 text-amber-600" />}
        <div>
          <div className="font-display text-lg font-bold text-slate-900">Test « enlevez le modèle » : {t.verdict.garder_le_modele ? "on garde le modèle" : "on garde la base simple"}</div>
          <p className="text-sm text-slate-700">{t.verdict.texte}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1.1fr_1fr]">
        <Card title="Modèle contre base simple" subtitle={`On alerte sur les ${t.part_alertee_pct} % de créneaux jugés les plus risqués, puis on compte`}>
          <div className="overflow-x-auto"><table className="w-full text-sm">
            <thead><tr className="border-b border-slate-200 text-left text-[0.72rem] font-bold uppercase tracking-wider text-slate-400">
              <th className="py-2">Mesure à suivre</th><th className="py-2 text-right">Modèle</th><th className="py-2 text-right">Base simple</th></tr></thead>
            <tbody>
              <Row label="Qualité du classement (AUC, 0,5 = hasard)" m={m.auc.toFixed(3)} b={b.auc.toFixed(3)} better={m.auc > b.auc ? "m" : "b"} />
              <Row label="Incidents réels repérés" m={`${m.detectes_pct} %`} b={`${b.detectes_pct} %`} better={(m.detectes_pct ?? 0) > (b.detectes_pct ?? 0) ? "m" : "b"} />
              <Row label="Risques réels manqués" m={m.manques} b={b.manques} better={m.manques < b.manques ? "m" : "b"} />
              <Row label="Fausses alertes par chantier et par semaine" m={m.fausses_par_chantier_semaine} b={b.fausses_par_chantier_semaine} better={m.fausses_par_chantier_semaine < b.fausses_par_chantier_semaine ? "m" : "b"} />
              <Row label="Stabilité du classement d'un chantier à l'autre" m={`${t.stabilite_pct} %`} b="—" better={null} />
            </tbody>
          </table></div>
          <p className="mt-3 text-xs text-slate-500">Base simple : fréquence des incidents par zone, apprise sur les chantiers d'entraînement. Pour mémoire, une régression logistique obtient une AUC de {t.regression_logistique_auc}.</p>
        </Card>

        <Card title="Chaque groupe de chantiers de test" subtitle="Les chantiers de test ne sont jamais utilisés pour l'entraînement">
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart data={folds} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid stroke="#eef1f5" vertical={false} />
                <XAxis dataKey="nom" tick={{ fontSize: 12 }} />
                <YAxis domain={[0.4, 0.8]} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="auc_modele" name="Modèle" fill="#1f3d6e" radius={[5, 5, 0, 0]} />
                <Bar dataKey="auc_base" name="Base simple" fill="#9aa4b4" radius={[5, 5, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="text-xs text-slate-500">Zone classée la plus risquée dans chaque groupe : {[...new Set(t.folds.map((f) => ZONE_LABEL[f.zone_top] ?? f.zone_top))].join(", ")}.</p>
        </Card>
      </div>

      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-[1.1fr_1fr]">
        <Card title={`Ce que la prédiction rend pour ${site?.nom ?? "ce chantier"}`} subtitle="Une liste ordonnée des types de risques et ce qui l'explique · comparée à la base simple">
          {!rq ? <Skeleton className="h-48" /> : (
            <>
              <ol className="divide-y divide-slate-100">
                {rq.classement.map((r) => (
                  <li key={r.id} className="flex gap-3 py-2.5">
                    <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-night-50 text-sm font-bold text-night-700">{r.rang}</span>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center justify-between gap-2 text-sm">
                        <b className="text-slate-800">{r.risque}</b>
                        <span className="text-xs text-slate-400">{r.rang === r.rang_base ? "même rang que la base" : `base simple : rang ${r.rang_base}`}</span>
                      </div>
                      <ul className="mt-0.5 text-xs text-slate-500">{r.facteurs.map((f) => <li key={f}>• {f}</li>)}</ul>
                    </div>
                  </li>
                ))}
              </ol>
              <p className={clsx("mt-3 rounded-xl p-3 text-sm", rq.le_modele_change_l_ordre ? "bg-night-50 text-night-800" : "bg-slate-50 text-slate-600")}>{rq.verdict}</p>
              {rq.non_concernes.length > 0 && <p className="mt-2 text-xs text-slate-400">Non concerné ici : {rq.non_concernes.join(", ")}.</p>}
            </>
          )}
        </Card>
        <div className="grid content-start gap-5">
          <Card title="Ce qui pèse le plus dans le modèle">
            <ul className="space-y-2">
              {t.importance.map((x) => (
                <li key={x.facteur}>
                  <div className="flex justify-between text-sm"><span className="text-slate-700">{FACTEURS[x.facteur] ?? x.facteur}</span><span className="text-slate-500">{x.poids} %</span></div>
                  <div className="mt-1 h-1.5 rounded-full bg-slate-100"><div className="h-full rounded-full bg-night-600" style={{ width: `${x.poids * 3}%` }} /></div>
                </li>
              ))}
            </ul>
          </Card>
          <Card title="Lire ces chiffres honnêtement">
            <ul className="space-y-2 text-sm text-slate-600">
              <li className="flex gap-2"><TriangleAlert size={16} className="mt-0.5 shrink-0 text-amber-600" />Données <b>simulées</b> : le test montre la méthode, pas la performance réelle. Le vrai test se fera sur les chantiers pilotes.</li>
              <li className="flex gap-2"><FlaskConical size={16} className="mt-0.5 shrink-0 text-night-600" />Stratégie : pré-entraîner sur des rapports d'accidents publics, ajuster avec les chantiers marocains en comptant les presque-accidents, comparer à la base simple.</li>
              <li className="flex gap-2"><ShieldAlert size={16} className="mt-0.5 shrink-0 text-brand-600" />Le modèle aide seulement à choisir l'ordre des priorités. Une mesure obligatoire ne dépend jamais d'une prédiction.</li>
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
