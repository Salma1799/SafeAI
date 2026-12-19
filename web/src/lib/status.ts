import type { Status } from "./api";

export const STATUS: Record<Status, { label: string; color: string; bg: string; text: string; ring: string }> = {
  securise: { label: "Sécurisé", color: "#2e9d46", bg: "bg-emerald-50", text: "text-emerald-700", ring: "ring-emerald-200" },
  attention: { label: "À surveiller", color: "#e0a400", bg: "bg-amber-50", text: "text-amber-700", ring: "ring-amber-200" },
  danger: { label: "Danger", color: "#d92d20", bg: "bg-red-50", text: "text-red-700", ring: "ring-red-200" },
  a_verifier: { label: "À vérifier", color: "#7a5af8", bg: "bg-violet-50", text: "text-violet-700", ring: "ring-violet-200" },
};
export const STATUS_ORDER: Status[] = ["securise", "attention", "danger", "a_verifier"];

export const ZONE_LABEL: Record<string, string> = {
  gros_oeuvre: "Gros œuvre", levage_grue: "Levage (grue)", fouilles: "Fouilles", general: "Tout le chantier",
};

export const KIND_LABEL: Record<string, string> = {
  tremie: "Trémie", rive: "Bord de dalle", echafaudage: "Échafaudage", levage: "Levage", electricite: "Électricité",
  epi: "EPI", circulation: "Circulation", fouille: "Fouille", meteo: "Météo", presque_accident: "Presque-accident",
};

export const QUAD_STYLE = [
  { border: "border-brand-300", bg: "bg-brand-50/60", dot: "#e30613" },
  { border: "border-site-400", bg: "bg-site-50", dot: "#f5a700" },
  { border: "border-night-200", bg: "bg-night-50/70", dot: "#2f528a" },
  { border: "border-slate-300", bg: "bg-slate-50", dot: "#9aa4b4" },
];

export function riskLevel(score: number | null | undefined) {
  if (score == null) return { label: "—", color: "#9aa4b4" };
  if (score >= 85) return { label: "Élevé", color: "#d92d20" };
  if (score >= 60) return { label: "Modéré", color: "#e0a400" };
  return { label: "Faible", color: "#2e9d46" };
}

export function ago(iso: string) {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return "à l'instant";
  if (s < 3600) return `il y a ${Math.round(s / 60)} min`;
  if (s < 86400) return `il y a ${Math.round(s / 3600)} h`;
  return `il y a ${Math.round(s / 86400)} j`;
}

export const fmtFloor = (f: number) => (f === 0 ? "Sol" : `R+${f}`);

export const EQUIPE_LABEL: Record<string, string> = {
  tous: "Tout le monde", coffreurs: "Coffreurs et maçons", ferrailleurs: "Ferrailleurs", levage: "Grutier et élingueurs",
  engins: "Conducteurs d'engins", electriciens: "Électriciens", echafaudeurs: "Échafaudeurs", terrassiers: "Terrassiers",
};

export const NM_STATUT: Record<string, { label: string; cls: string }> = {
  signale: { label: "Signalé", cls: "bg-red-50 text-red-700" },
  analyse: { label: "En analyse", cls: "bg-amber-50 text-amber-700" },
  traite: { label: "Traité", cls: "bg-emerald-50 text-emerald-700" },
};

export const COST_CLS: Record<string, string> = {
  Faible: "bg-emerald-50 text-emerald-700", Moyen: "bg-amber-50 text-amber-700", Élevé: "bg-red-50 text-red-700",
};

export const JOURS = ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"];
export const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
export const fmtDate = (iso: string) => {
  const d = new Date(iso);
  return `${d.getDate()} ${MOIS[d.getMonth()].slice(0, 4)}. · ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
};
