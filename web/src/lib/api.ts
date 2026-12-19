export type Status = "securise" | "attention" | "danger" | "a_verifier";

export interface SiteSummary { id: string; nom: string; ville: string; adresse: string; description: string; danger: number; points: number }
export interface Zone { id: string; nom: string; label: string; rect: [number, number, number, number]; score: number | null; danger: number; points: number }
export interface SiteDetail {
  id: string; nom: string; ville: string; adresse: string; description: string; lat: number; lon: number;
  building: { x: number; y: number; w: number; d: number; floors: number; built: number; pit?: number };
  crane: { x: number; y: number; h: number; jib: number; angle: number } | null;
  fiche: { etages: number; effectif: number; sous_traitants: number; engins: number; phases: string[]; temp_max: number;
    vent_max: number; quasi_accidents_7j: number; non_conformites: number; casques_manquants: number; echafaudages: boolean;
    tremies: boolean; profondeur_fouille: number; travaux_electriques: boolean; travail_nuit: boolean };
  fiche_saisie: FicheInput & { nom: string }; region: string;
  scores: Record<string, number>; zones: Zone[]; counts: Record<Status, number>;
}
export interface Point {
  n: number; label: string; kind: string; zone: string; floor: number; x: number; y: number; z: number; status: Status;
  status_label: string; title: string; description: string; advice: string; mesure: string; source: string; observed_at: string;
  verification?: { verdict: "confirme" | "fausse_alerte" | "corrige"; a: string } | null;
}
export interface PointDetail extends Point {
  mesure_detail: { code: string; mesure: string; risque: string; obligatoire: boolean; responsable: string; consigne: Consigne } | null;
  history: { date: string; status: Status }[];
}
export interface PlanRow {
  rang: number; code: string; mesure: string; risque: string; priorite: string; quadrant: number; criticite: number;
  gravite: string; cout: string; cout_niveau: number; ordre_grandeur: string; obligatoire: boolean; responsable: string;
  zone: string; fait: boolean; probabilite: number; type: string; origine: string; equipes: string[]; reference: string; constat: string; aujourdhui: boolean;
}
export interface Validation { site: string; jour: string; par: string; commentaire: string; codes: string[]; a: string }
export interface Plan {
  rows: PlanRow[]; quadrants: { nom: string; sous_titre: string }[]; briefing: string; scores: Record<string, number>;
  catalogue: number; possibles: number; du_jour: string[]; objectif_du_jour: number; validation: Validation | null; calcule_en_ms: number;
}
export interface FicheInput {
  nom: string; ville: string; region: string; adresse: string; nb_etages: number; effectif: number; nb_sous_traitants: number;
  phases: string[]; echafaudages: boolean; tremies: boolean; profondeur_fouille: number; travaux_electriques: boolean;
  travail_nuit: boolean; saison_ete: boolean; nouveaux_ouvriers: number; type_chantier: string; nb_engins: number; quasi_accidents_7j: number; taux_non_conformite: number;
}
export interface Verification { question: string; choix: string[]; bonne: number }
export interface Consigne { code: string; texte: string; verification: Verification }
export interface Briefing {
  consignes: Consigne[]; texte: string; source: string; llm?: string; llm_disponible: boolean; valide: Validation | null;
  equipes: { id: string; nom: string; consignes: Consigne[]; texte: string }[];
  envoyes: { equipe: string; canal: string; a: string }[]; chantier: string; mesures: PlanRow[]; quiz: { reponses: number; justes: number };
}
export interface NearMiss {
  id: number; site: string; date: string; zone: string; categorie: string; description: string; gravite: number; source: string;
  statut: "signale" | "analyse" | "traite"; cause: string; action: string; mesure: string; cree_le: string; traite_le: string | null;
}
export interface Report {
  chantier: string; date: string;
  plan: { referentiel: number; possibles: number; du_jour: number; faites_du_jour: number; obligatoires: number; calcule_en_ms: number; valide: Validation | null };
  protections: { constatees: number; corrigees: number; points_danger: number; points: number };
  presque_accidents: { total: number; traites: number; en_cours: number; delai_moyen_h: number | null };
  briefings: { jours: number; aujourdhui: boolean; total: number };
  constats: { verifies: number; fausses_alertes: number; confirmes: number }; quiz: { reponses: number; justes: number };
  temps_hse: { minutes_par_plan: number; plans: number; hypothese: boolean };
  historique: { jour: string; mesures: number; briefing: boolean }[];
  journal: { id: number; a: string; acteur: string; action: string; detail: string }[];
  scores: Record<string, number>;
}
export interface Constat { id: number; a: string; personnes: number; avec_casque: number; sans_casque: number; avec_gilet: number; sans_gilet: number; ms: number | null; source: string }
export interface Risques {
  classement: { id: string; risque: string; rang: number; niveau: string; rang_base: number; facteurs: string[] }[];
  base_simple: { risque: string; rang: number }[]; le_modele_change_l_ordre: boolean; verdict: string; non_concernes: string[];
}
export interface ModelResult { auc: number; incidents: number; manques: number; detectes_pct: number | null; fausses_alertes: number; fausses_par_chantier_semaine: number }
export interface ModelTest {
  donnees: { chantiers: number; creneaux: number; incidents: number; simulees: boolean; groupes_de_test: number };
  modele: ModelResult; base_simple: ModelResult; regression_logistique_auc: number; gain_auc: number; stabilite_pct: number;
  part_alertee_pct: number; verdict: { garder_le_modele: boolean; texte: string };
  folds: { groupe: number; chantiers_test: number; auc_modele: number; auc_base: number; zone_top: string }[];
  importance: { facteur: string; poids: number }[];
}
export interface Checklist {
  constats: { type: string; code: string; zone: string; points: number[]; titre: string; lieu: string; statut: Status; verifie: boolean }[];
  relances: { type: string; code: string; titre: string; responsable: string }[]; non_verifie: string[]; doublons_regroupes: number;
}
export interface Health { ok: boolean; version: string; hors_ligne: boolean; llm: boolean; modele_vision: string; images_conservees: boolean; referentiel: number }
export interface Alert {
  id: string; niveau: "urgent" | "attention" | "info"; type: string; point: number | null; titre: string; texte: string;
  conseil: string; lieu: string; date: string; source: string; lu: boolean; site: string; site_nom: string;
}
export interface Weather {
  available: boolean; source?: string;
  today?: { temp_max: number; temp_min: number; vent_max: number; rafales: number; pluie_proba: number; label: string; icon: string };
  days?: { date: string; tmax: number; tmin: number; vent: number; rafales: number; pluie: number; label: string; icon: string }[];
  hours?: { heure: string; temp: number; rafales: number }[];
  alerts?: { niveau: string; titre: string; texte: string }[];
}
export interface Device { id: string; type: string; label: string; zone: string; pos: [number, number]; seen: number; online: boolean; last_seen: string }

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, credentials: "same-origin", ...init });
  if (r.status === 401 && path !== "/api/auth/login") window.dispatchEvent(new Event("safeai:session-expiree"));
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).detail ?? msg; } catch { /* réponse non JSON */ }
    throw new Error(msg);
  }
  return r.json() as Promise<T>;
}

export const api = {
  login: (email: string, password: string) =>
    req<{ token: string; user: { email: string; nom: string; entreprise: string } }>("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  me: () => req<{ user: { email: string; nom: string; entreprise: string } }>("/api/auth/me"),
  logout: () => req("/api/auth/logout", { method: "POST" }),
  sites: () => req<SiteSummary[]>("/api/sites"),
  site: (id: string) => req<SiteDetail>(`/api/sites/${id}`),
  points: (id: string) => req<Point[]>(`/api/sites/${id}/points`),
  point: (id: string, n: number) => req<PointDetail>(`/api/sites/${id}/points/${n}`),
  plan: (id: string) => req<Plan>(`/api/sites/${id}/plan`),
  toggle: (id: string, code: string) => req<{ code: string; fait: boolean }>(`/api/sites/${id}/plan/${code}/toggle`, { method: "POST" }),
  alerts: (id: string) => req<Alert[]>(`/api/sites/${id}/alerts`),
  readAlert: (aid: string) => req(`/api/alerts/${aid}/read`, { method: "POST" }),
  readAll: (id: string) => req(`/api/sites/${id}/alerts/read-all`, { method: "POST" }),
  weather: (id: string) => req<Weather>(`/api/sites/${id}/weather`),
  devices: (id: string) => req<Device[]>(`/api/sites/${id}/devices`),
  addDevice: (id: string, body: { id: string; type: string; zone: string }) =>
    req<{ id: string; key: string }>(`/api/sites/${id}/devices`, { method: "POST", body: JSON.stringify(body) }),
  portfolio: () => req<{ top: { chantier: string; risque: number; incidents: number }[]; importance: { facteur: string; poids: number }[];
    zones: { zone: string; risque: number }[]; auc: number; n: number }>("/api/portfolio"),
  health: () => req<Health>("/api/health"),
  createSite: (b: FicheInput) => req<{ id: string }>("/api/sites", { method: "POST", body: JSON.stringify(b) }),
  updateFiche: (id: string, b: FicheInput) => req<{ ok: boolean }>(`/api/sites/${id}/fiche`, { method: "PUT", body: JSON.stringify(b) }),
  validate: (id: string, par: string, commentaire: string) =>
    req<Validation>(`/api/sites/${id}/plan/validate`, { method: "POST", body: JSON.stringify({ par, commentaire }) }),
  unvalidate: (id: string) => req(`/api/sites/${id}/plan/validate`, { method: "DELETE" }),
  briefing: (id: string, llm = false) => req<Briefing>(`/api/sites/${id}/briefing${llm ? "?llm=true" : ""}`),
  briefingSent: (id: string, equipe: string, canal: string) =>
    req(`/api/sites/${id}/briefing/sent`, { method: "POST", body: JSON.stringify({ equipe, canal }) }),
  nearMisses: (id: string) => req<NearMiss[]>(`/api/sites/${id}/near-misses`),
  addNearMiss: (id: string, b: { zone: string; categorie: string; description: string; gravite: number; source: string; mesure: string }) =>
    req<NearMiss>(`/api/sites/${id}/near-misses`, { method: "POST", body: JSON.stringify(b) }),
  updateNearMiss: (nid: number, b: Partial<Pick<NearMiss, "statut" | "cause" | "action" | "mesure">>) =>
    req<NearMiss>(`/api/near-misses/${nid}`, { method: "PATCH", body: JSON.stringify(b) }),
  quiz: (id: string, equipe: string, code: string, choix: number) =>
    req<{ juste: boolean; bonne: number; consigne: string }>(`/api/sites/${id}/briefing/quiz`, { method: "POST", body: JSON.stringify({ equipe, code, choix }) }),
  risques: (id: string) => req<Risques>(`/api/sites/${id}/risques`),
  modelTest: () => req<ModelTest>("/api/model/test"),
  checklist: (id: string) => req<Checklist>(`/api/sites/${id}/checklist`),
  verify: (id: string, n: number, verdict: string) => req(`/api/sites/${id}/points/${n}/verify`, { method: "POST", body: JSON.stringify({ verdict }) }),
  report: (id: string) => req<Report>(`/api/sites/${id}/report`),
  constats: (id: string) => req<Constat[]>(`/api/sites/${id}/constats`),
  ppe: async (id: string, file?: Blob, source?: string) => {
    const fd = new FormData();
    if (file) fd.append("file", file, "image.jpg");
    const r = await fetch(`/api/sites/${id}/vision/ppe${source ? `?source=${encodeURIComponent(source)}` : ""}`, { method: "POST", body: fd, credentials: "same-origin" });
    if (r.status === 401) window.dispatchEvent(new Event("safeai:session-expiree"));
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? "Analyse indisponible");
    return r.json() as Promise<{ avec_casque: number; sans_casque: number; avec_gilet: number; sans_gilet: number; personnes: number;
      taux_conformite: number | null; image: string; image_conservee: boolean; temps_ms: number; modele: string;
      detections: { label: string; kind: string; conf: number; missing: boolean }[] }>;
  },
};
