import { useEffect, useState } from "react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, PageHeader, Skeleton, StatCard } from "../components/ui";
import { api } from "../lib/api";
import { ZONE_LABEL } from "../lib/status";

const FACTEURS: Record<string, string> = {
  heures_poste: "Heures de poste cumulées", nb_engins: "Engins en circulation", nb_quasi_accidents_7j: "Presque-accidents (7 j)",
  taux_non_conformite_paq: "Non-conformités", temp_c: "Température", vent_kmh: "Vent", nb_sous_traitants: "Sous-traitants",
  heure: "Heure de la journée", zone: "Zone", region: "Ville",
};

export default function Portfolio() {
  const [d, setD] = useState<Awaited<ReturnType<typeof api.portfolio>> | null>(null);
  useEffect(() => { api.portfolio().then(setD).catch(() => undefined); }, []);
  if (!d) return <Skeleton className="h-96" />;
  const imp = d.importance.map((x) => ({ ...x, nom: FACTEURS[x.facteur] ?? x.facteur }));
  return (
    <div>
      <PageHeader title="Tous les chantiers" subtitle="Ce que le modèle apprend des chantiers passés · jeu de 60 chantiers simulés en attendant les données du pilote" />
      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="Chantiers dans le modèle" value={d.n} icon={<span>🏗️</span>} tone="#2f528a" sub="données simulées" />
        <StatCard label="Qualité du classement (AUC)" value={d.auc.toFixed(2)} icon={<span>🎯</span>} tone="#c98a00" sub="testée sur des chantiers jamais vus" pct={d.auc * 100} />
        <StatCard label="Zone la plus risquée" value={ZONE_LABEL[d.zones[0].zone] ?? d.zones[0].zone} icon={<span>⚠️</span>} tone="#d92d20" sub={`${d.zones[0].risque} % de risque d'incident par créneau`} />
        <StatCard label="Premier facteur" value={imp[0].poids} unit="%" icon={<span>📈</span>} tone="#2e9d46" sub={imp[0].nom} />
      </div>
      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <Card title="Chantiers à regarder en premier" subtitle="Risque prédit sur des chantiers jamais vus par le modèle">
          <ul className="divide-y divide-slate-100">
            {d.top.map((t, i) => (
              <li key={t.chantier} className="flex items-center gap-3 py-2.5">
                <span className="w-6 text-sm font-bold text-slate-400">{i + 1}</span>
                <span className="w-20 font-semibold text-slate-800">{t.chantier}</span>
                <div className="h-2 flex-1 rounded-full bg-slate-100"><div className="h-full rounded-full bg-brand-500" style={{ width: `${(t.risque / d.top[0].risque) * 100}%` }} /></div>
                <span className="w-16 text-right text-sm font-semibold text-slate-700">{t.risque} %</span>
                <span className="w-24 text-right text-xs text-slate-500">{t.incidents} incidents</span>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="Ce qui fait monter le risque" subtitle="Poids de chaque facteur dans le modèle (LightGBM)">
          <div className="h-80">
            <ResponsiveContainer>
              <BarChart data={imp} layout="vertical" margin={{ left: 40, right: 30 }}>
                <XAxis type="number" hide />
                <YAxis type="category" dataKey="nom" width={170} tick={{ fontSize: 12 }} />
                <Tooltip formatter={(v) => `${v} %`} />
                <Bar dataKey="poids" radius={[0, 6, 6, 0]} label={{ position: "right", fontSize: 12, formatter: (v: number) => `${v} %` }}>
                  {imp.map((_, i) => <Cell key={i} fill={i === 0 ? "#e30613" : "#2f528a"} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
