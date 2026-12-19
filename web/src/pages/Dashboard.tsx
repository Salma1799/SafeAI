import clsx from "clsx";
import { AlertTriangle, ArrowRight, Camera, CheckCircle2, ClipboardCheck, CloudSun, MapPin, Megaphone, ShieldCheck, Volume2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card, LevelBadge, Skeleton } from "../components/ui";
import { api, type Briefing, type Plan, type Risques, type Weather } from "../lib/api";
import { COST_CLS, JOURS, ago } from "../lib/status";
import { useApp } from "../lib/store";
import { speak } from "../lib/voice";

function Kpi({ value, label, tone, icon, to }: { value: React.ReactNode; label: string; tone: string; icon: React.ReactNode; to: string }) {
  return (
    <Link to={to} className="card group flex items-start justify-between gap-3 p-4 transition hover:-translate-y-0.5 hover:shadow-lift">
      <div>
        <div className="font-display text-[2rem] font-extrabold leading-none" style={{ color: tone }}>{value}</div>
        <div className="mt-2 text-[0.85rem] font-medium text-slate-600">{label}</div>
      </div>
      <span className="grid h-9 w-9 place-items-center rounded-xl" style={{ background: tone + "14", color: tone }}>{icon}</span>
    </Link>
  );
}

export default function Dashboard() {
  const { site, points, alerts, siteId } = useApp();
  const [plan, setPlan] = useState<Plan | null>(null);
  const [brief, setBrief] = useState<Briefing | null>(null);
  const [w, setW] = useState<Weather | null>(null);
  const [rq, setRq] = useState<Risques | null>(null);
  const load = () => Promise.all([api.plan(siteId).then(setPlan), api.briefing(siteId).then(setBrief), api.risques(siteId).then(setRq)]);
  useEffect(() => {
    setPlan(null);
    load().catch(() => undefined);
    api.weather(siteId).then(setW).catch(() => undefined);
  }, [siteId]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!site) return <div className="grid gap-4"><Skeleton className="h-24" /><Skeleton className="h-64" /></div>;

  const d = new Date();
  const today = plan ? plan.du_jour.map((c) => plan.rows.find((r) => r.code === c)!).filter(Boolean) : [];
  const urgentToday = today.filter((r) => !r.fait).length;
  const toCheck = points.filter((p) => p.status === "a_verifier" || p.status === "attention").length;
  const exposed = [...points].filter((p) => p.status === "danger").sort((a, b) => b.floor - a.floor)[0];
  const topZone = [...site.zones].filter((z) => z.score != null).sort((a, b) => (b.score ?? 0) - (a.score ?? 0))[0];
  const camAlert = points.filter((p) => p.status === "danger" && p.source.startsWith("CAM")).sort((a, b) => a.observed_at < b.observed_at ? 1 : -1)[0];
  const briefSent = (brief?.envoyes.length ?? 0) > 0;
  const urgent = alerts.filter((a) => a.niveau === "urgent" && !a.lu);

  const toggle = async (code: string) => { await api.toggle(siteId, code); setPlan(await api.plan(siteId)); };

  return (
    <div>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1>{site.nom} · R+{site.fiche.etages}</h1>
          <p className="mt-1 text-[0.95rem] text-slate-500">
            {site.description} · {site.fiche.effectif} ouvriers{site.crane ? " · 1 grue" : ""}
            {w?.available && w.today ? ` · ${Math.round(w.today.temp_max)} °C prévus` : ""}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="chip bg-white px-3 py-1.5 text-sm text-slate-600 ring-1 ring-slate-200">
            {JOURS[d.getDay()][0].toUpperCase() + JOURS[d.getDay()].slice(1)} · {String(d.getHours()).padStart(2, "0")}:{String(d.getMinutes()).padStart(2, "0")}
          </span>
          <a href={`/api/sites/${siteId}/plan.pdf`} className="btn-ghost">PDF du jour</a>
          <Link to="/prevention" className="btn-primary">Plan de prévention<ArrowRight size={16} /></Link>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <Kpi to="/prevention" value={plan ? urgentToday : "—"} label={urgentToday > 1 ? "mesures urgentes aujourd'hui" : "mesure urgente aujourd'hui"} tone="#d92d20" icon={<AlertTriangle size={19} />} />
        <Kpi to="/constats" value={toCheck} label="constats à vérifier" tone="#1b1f2a" icon={<Camera size={19} />} />
        <Kpi to={exposed ? `/point/${exposed.n}` : "/3d-chantier"} value={exposed ? (exposed.floor ? `R+${exposed.floor}` : "Sol") : topZone ? `${Math.round(topZone.score!)}` : "—"}
          label={exposed ? "zone la plus exposée" : `risque max · ${topZone?.nom ?? ""}`} tone="#c98a00" icon={<MapPin size={19} />} />
        <Kpi to="/briefing" value={briefSent ? <CheckCircle2 size={34} /> : "—"} label={briefSent ? "briefing du matin fait" : "briefing du matin à faire"} tone={briefSent ? "#2f528a" : "#9aa4b4"} icon={<Megaphone size={19} />} />
      </div>

      <div className="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-[1.45fr_1fr]">
        <Card title="Plan de prévention du jour"
          subtitle={plan ? `${plan.du_jour.length} mesures gardées sur ${plan.possibles} possibles · calculé en ${plan.calcule_en_ms} ms` : "…"}
          actions={<span className="chip whitespace-nowrap bg-site-100 text-site-700">Urgent et peu coûteux d'abord</span>}>
          {!plan ? <Skeleton className="h-56" /> : (
            <>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-100 text-left text-[0.72rem] font-bold uppercase tracking-wider text-slate-400">
                    <th className="w-8 py-2" /><th className="py-2">Mesure</th><th className="hidden py-2 md:table-cell">Risque évité</th><th className="hidden py-2 sm:table-cell">Coût</th><th className="py-2 text-right">Statut</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {today.map((r) => (
                    <tr key={r.code} className="align-top">
                      <td className="py-2.5"><input type="checkbox" aria-label={`Fait : ${r.mesure}`} checked={r.fait} onChange={() => toggle(r.code)} /></td>
                      <td className={clsx("py-2.5 pr-3", r.fait ? "text-slate-400 line-through" : "font-medium text-slate-800")}>
                        <span className={clsx("mr-2 inline-block h-2 w-2 rounded-full", r.quadrant === 0 ? "bg-brand-500" : "bg-site-500")} />
                        {r.mesure}
                        {r.constat && <span className="chip ml-2 bg-red-50 px-1.5 text-[0.68rem] text-red-700">{r.constat}</span>}
                        <span className="mt-0.5 block text-[0.75rem] font-normal text-slate-400">{r.type} · parce que : {r.origine.toLowerCase()}</span>
                      </td>
                      <td className="hidden py-2.5 pr-3 text-slate-600 md:table-cell">{r.risque}</td>
                      <td className="hidden py-2.5 sm:table-cell"><span className={clsx("chip", COST_CLS[r.cout])}>{r.cout}</span></td>
                      <td className="py-2.5 text-right">
                        {r.fait ? <span className="chip whitespace-nowrap bg-emerald-50 text-emerald-700">Fait</span> : <span className="chip whitespace-nowrap bg-red-50 text-red-700">À faire</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-[0.82rem] text-slate-500">
                <span>Mesures obligatoires toujours incluses · {plan.validation ? <b className="text-emerald-700">plan validé par {plan.validation.par}</b> : "plan à valider par le responsable HSE"}</span>
                <Link to="/prevention" className="font-semibold text-brand-600 hover:underline">Les {plan.possibles} mesures</Link>
              </div>
            </>
          )}
        </Card>

        <div className="grid content-start gap-5">
          <Card title={camAlert ? `Caméra · ${camAlert.label}` : "Caméras et constats"}
            actions={camAlert && <span className="chip bg-red-50 text-red-700">À vérifier</span>}>
            {camAlert ? (
              <Link to={`/point/${camAlert.n}`} className="block">
                <div className="relative overflow-hidden rounded-xl bg-night-900">
                  <img src="/chantier.png" alt="" className="h-40 w-full object-cover opacity-80" />
                  <div className="absolute left-[46%] top-[24%] h-[56%] w-[16%] rounded border-2 border-site-400">
                    <span className="absolute -top-5 left-0 whitespace-nowrap rounded bg-site-400 px-1.5 text-[0.65rem] font-bold text-night-950">{camAlert.title}</span>
                  </div>
                </div>
                <p className="mt-2 text-sm text-slate-600">{camAlert.description}</p>
                <p className="mt-1 text-xs text-slate-400">{ago(camAlert.observed_at)} · alerte envoyée au chef de chantier · aucune identification de la personne</p>
              </Link>
            ) : <p className="text-sm text-slate-500">Aucun danger vu par les caméras.</p>}
          </Card>

          <section className="rounded-2xl bg-night-700 p-5 text-white shadow-card">
            <div className="flex items-center justify-between">
              <div className="text-[0.72rem] font-bold uppercase tracking-[0.14em] text-night-200">Briefing du matin</div>
              {brief && <button onClick={() => speak(brief.texte.split("\n"))} className="rounded-lg bg-white/10 p-1.5 hover:bg-white/20" aria-label="Écouter"><Volume2 size={16} /></button>}
            </div>
            {!brief ? <Skeleton className="mt-3 h-16 bg-white/10" /> : (
              <>
                <p className="mt-2 text-[0.95rem] leading-relaxed">« {brief.consignes.slice(0, 2).map((c) => c.texte).join(" ")} »</p>
                <p className="mt-2 text-sm text-night-200">Question de vérification : {brief.consignes[0]?.verification.question}</p>
                <Link to="/briefing" className="mt-3 inline-flex items-center gap-1 text-sm font-semibold text-site-300 hover:underline">Briefing par équipe<ArrowRight size={14} /></Link>
              </>
            )}
          </section>
        </div>
      </div>

      <div className="mt-5 grid grid-cols-1 gap-5 lg:grid-cols-3">
        <Card title="Risques les plus probables" subtitle="Classés pour ce chantier, avec ce qui explique le classement · jamais une probabilité d'accident">
          {!rq ? <Skeleton className="h-40" /> : (
            <ol className="space-y-2.5">
              {rq.classement.slice(0, 4).map((r) => (
                <li key={r.id} className="flex gap-3">
                  <span className={`grid h-7 w-7 shrink-0 place-items-center rounded-full text-sm font-bold ${r.rang === 1 ? "bg-brand-500 text-white" : r.rang <= 3 ? "bg-site-100 text-site-700" : "bg-slate-100 text-slate-500"}`}>{r.rang}</span>
                  <div className="min-w-0">
                    <div className="text-sm font-semibold text-slate-800">{r.risque}</div>
                    <div className="truncate text-xs text-slate-500" title={r.facteurs.join(" · ")}>{r.facteurs[0]}</div>
                  </div>
                </li>
              ))}
            </ol>
          )}
        </Card>
        <Card title="Points de contrôle" subtitle={`${points.length} points suivis · caméras, drone, chef`}>
          <div className="grid grid-cols-2 gap-3 text-sm">
            <div className="rounded-xl bg-emerald-50 p-3"><ShieldCheck size={16} className="text-emerald-600" /><b className="mt-1 block text-xl text-emerald-800">{site.counts.securise}</b>sécurisés</div>
            <div className="rounded-xl bg-red-50 p-3"><AlertTriangle size={16} className="text-red-600" /><b className="mt-1 block text-xl text-red-800">{site.counts.danger}</b>dangers</div>
            <div className="rounded-xl bg-amber-50 p-3"><ClipboardCheck size={16} className="text-amber-600" /><b className="mt-1 block text-xl text-amber-800">{site.counts.attention}</b>à surveiller</div>
            <div className="rounded-xl bg-violet-50 p-3"><Camera size={16} className="text-violet-600" /><b className="mt-1 block text-xl text-violet-800">{site.counts.a_verifier}</b>à vérifier</div>
          </div>
          <Link to="/3d-chantier" className="mt-3 inline-block text-sm font-semibold text-brand-600 hover:underline">Ouvrir la 3D du chantier</Link>
        </Card>
        <Card title="Alertes urgentes" actions={<Link to="/alertes" className="text-sm font-semibold text-brand-600 hover:underline">Toutes</Link>}>
          <ul className="space-y-2.5">
            {urgent.length === 0 && <li className="text-sm text-slate-500">Aucune alerte urgente non lue.</li>}
            {urgent.slice(0, 4).map((a) => (
              <li key={a.id}>
                <Link to={a.point ? `/point/${a.point}` : a.type === "presque_accident" ? "/presque-accidents" : "/alertes"} className="block rounded-xl border border-slate-200 p-2.5 hover:bg-slate-50">
                  <div className="flex items-center justify-between"><LevelBadge niveau={a.niveau} /><span className="text-xs text-slate-400">{ago(a.date)}</span></div>
                  <div className="mt-1 text-sm font-semibold leading-snug text-slate-900">{a.titre}</div>
                </Link>
              </li>
            ))}
            {w?.available && w.today && (
              <li className="flex items-center gap-2 text-xs text-slate-500"><CloudSun size={14} />{w.today.label} · rafales {Math.round(w.today.rafales)} km/h</li>
            )}
          </ul>
        </Card>
      </div>
      <div className="mt-5 rounded-2xl border border-brand-100 bg-brand-50/50 px-5 py-3 text-sm text-slate-700">
        <b className="text-brand-700">Ce que SafeAI ne fait pas :</b> il ne remplace ni les garde-corps, ni le responsable HSE, ni le bureau de contrôle.
        Il ne commande aucun engin, n'autorise aucun accès et ne sert jamais à sanctionner un ouvrier. L'IA propose et alerte ; le chef de chantier décide.
      </div>
    </div>
  );
}
