import { CheckCircle2, Clock, Download, FileCheck2, Megaphone, ShieldCheck, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, PageHeader, Skeleton, StatCard } from "../components/ui";
import { api, type Report } from "../lib/api";
import { fmtDate } from "../lib/status";
import { useApp } from "../lib/store";

const ACTION: Record<string, string> = {
  mesure_faite: "Mesure faite", constat_confirme: "Constat confirmé", constat_fausse_alerte: "Fausse détection", constat_corrige: "Constat corrigé", mesure_rouverte: "Mesure rouverte", plan_valide: "Plan du jour validé", validation_annulee: "Validation annulée",
  presque_accident_signale: "Presque-accident signalé", presque_accident_analyse: "Presque-accident en analyse", presque_accident_traite: "Presque-accident traité",
  briefing_envoye: "Briefing envoyé", image_analysee: "Image analysée", chantier_cree: "Chantier créé",
  fiche_modifiee: "Fiche modifiée", appareil_ajoute: "Appareil ajouté",
};

export default function Reports() {
  const { siteId } = useApp();
  const [r, setR] = useState<Report | null>(null);
  useEffect(() => { setR(null); api.report(siteId).then(setR).catch(() => undefined); }, [siteId]);
  if (!r) return <Skeleton className="h-[70vh]" />;
  const { plan, protections: pr, presque_accidents: pa, briefings: b, temps_hse: t } = r;
  const hist = r.historique.map((h) => ({ ...h, label: new Date(h.jour).getDate() + "/" + (new Date(h.jour).getMonth() + 1) }));
  const evidence = [
    { ok: !!plan.valide, t: "Plan de prévention du jour validé par le responsable HSE" },
    { ok: plan.faites_du_jour > 0, t: `Mesures du jour réalisées et tracées (${plan.faites_du_jour}/${plan.du_jour})` },
    { ok: b.jours > 0, t: `Briefings du matin tenus (${b.jours} jours sur 14), ${r.quiz.justes}/${r.quiz.reponses} questions de vérification justes aujourd'hui` },
    { ok: r.constats.verifies > 0, t: `Constats vérifiés par le chef (${r.constats.verifies}, dont ${r.constats.fausses_alertes} fausses détections)` },
    { ok: pa.traites > 0, t: `Presque-accidents analysés et traités (${pa.traites}/${pa.total})` },
    { ok: true, t: "Aucune image conservée, pas d'identification des personnes" },
  ];

  return (
    <div>
      <PageHeader title="Rapports et impact" subtitle={`${r.chantier} · ce qui est mesuré avant l'accident : protections corrigées, presque-accidents traités, temps gagné par le HSE`}
        actions={<a href={`/api/sites/${siteId}/report.pdf`} className="btn-primary"><Download size={16} />Rapport PDF</a>} />
      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label="Protections corrigées" value={pr.corrigees} unit={`/ ${pr.constatees}`} icon={<ShieldCheck size={19} />} tone="#2e9d46"
          pct={pr.constatees ? (100 * pr.corrigees) / pr.constatees : 0} sub="dangers constatés puis traités" />
        <StatCard label="Presque-accidents traités" value={pa.traites} unit={`/ ${pa.total}`} icon={<TriangleAlert size={19} />} tone="#d92d20"
          pct={pa.total ? (100 * pa.traites) / pa.total : 0} sub={pa.delai_moyen_h != null ? `délai moyen ${pa.delai_moyen_h} h` : "aucun traité"} />
        <StatCard label="Briefings du matin" value={b.jours} unit="jours" icon={<Megaphone size={19} />} tone="#2f528a" sub={b.aujourdhui ? "fait aujourd'hui" : "pas encore aujourd'hui"} />
        <StatCard label="Temps HSE gagné" value={`≈ ${Math.round((t.plans * t.minutes_par_plan) / 60 * 10) / 10}`} unit="h" icon={<Clock size={19} />} tone="#c98a00"
          sub={`hypothèse : ${t.minutes_par_plan} min par plan, mesurée pendant le pilote`} />
      </div>
      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-[1.4fr_1fr]">
        <Card title="Mesures faites par jour" subtitle="14 derniers jours · les jours avec briefing sont en bleu foncé">
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart data={hist} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid stroke="#eef1f5" vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip formatter={(v) => [`${v} mesures`, ""]} labelFormatter={(l) => `Jour ${l}`} />
                <Bar dataKey="mesures" radius={[6, 6, 0, 0]}>
                  {hist.map((h) => <Cell key={h.jour} fill={h.briefing ? "#1f3d6e" : "#9aa4b4"} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title="Preuves de prévention" subtitle="Pour l'entreprise, les assureurs et le label Salama II">
          <ul className="space-y-2.5">
            {evidence.map((e) => (
              <li key={e.t} className="flex items-start gap-2.5 text-sm">
                {e.ok ? <CheckCircle2 size={18} className="mt-0.5 shrink-0 text-emerald-600" /> : <span className="mt-1 h-4 w-4 shrink-0 rounded-full border-2 border-slate-300" />}
                <span className={e.ok ? "text-slate-800" : "text-slate-500"}>{e.t}</span>
              </li>
            ))}
          </ul>
          <div className="mt-4 rounded-xl bg-slate-50 p-3 text-xs text-slate-500">
            <FileCheck2 size={14} className="mr-1 inline" />Plan calculé en {plan.calcule_en_ms} ms : {plan.referentiel} mesures au référentiel → {plan.possibles} possibles → {plan.du_jour} aujourd'hui ({plan.obligatoires} obligatoires toujours incluses).
          </div>
        </Card>
      </div>
      <Card className="mt-5" title="Journal d'audit" subtitle="Qui a fait quoi, quand · enregistré sur le PC du chantier">
        <div className="overflow-x-auto"><table className="w-full text-sm">
          <thead><tr className="border-b border-slate-100 text-left text-[0.72rem] font-bold uppercase tracking-wider text-slate-400"><th className="py-2">Date</th><th>Qui</th><th>Action</th><th>Détail</th></tr></thead>
          <tbody className="divide-y divide-slate-100">
            {r.journal.slice(0, 15).map((j) => (
              <tr key={j.id}><td className="whitespace-nowrap py-2 pr-4 text-slate-500">{fmtDate(j.a)}</td><td className="pr-4">{j.acteur}</td><td className="pr-4 font-medium">{ACTION[j.action] ?? j.action}</td><td className="text-slate-500">{j.detail}</td></tr>
            ))}
            {r.journal.length === 0 && <tr><td colSpan={4} className="py-4 text-center text-slate-400">Rien encore aujourd'hui : cochez une mesure ou validez le plan.</td></tr>}
          </tbody>
        </table></div>
      </Card>
    </div>
  );
}
