export type Status = "securise" | "attention" | "danger" | "a_verifier";

export interface SiteSummary { id: string; nom: string; ville: string; adresse: string; description: string; danger: number; points: number }
export interface Zone { id: string; nom: string; label: string; rect: [number, number, number, number]; score: number | null; danger: number; points: number }
export interface SiteDetail {
  id: string; nom: string; ville: string; adresse: string; description: string; lat: number; lon: number;
  building: { x: number; y: number; w: number; d: number; floors: number; built: number; pit?: number };
  crane: { x: number; y: number; h: number; jib: number; angle: number } | null;
  fiche: { etages: number; effectif: number; sous_traitants: number; engins: number; phases: string[]; temp_max: number;
    vent_max: number; quasi_accidents_7j: number; non_conformites: number; casques_manquants: number };
  scores: Record<string, number>; zones: Zone[]; counts: Record<Status, number>;
}
export interface Point {
  n: number; label: string; kind: string; zone: string; floor: number; x: number; y: number; z: number; status: Status;
  status_label: string; title: string; description: string; advice: string; mesure: string; source: string; observed_at: string;
}
export interface PointDetail extends Point {
  mesure_detail: { code: string; mesure: string; risque: string; obligatoire: boolean; responsable: string } | null;
  history: { date: string; status: Status }[];
}
export interface PlanRow {
  rang: number; code: string; mesure: string; risque: string; priorite: string; quadrant: number; criticite: number;
  gravite: string; cout: string; cout_niveau: number; ordre_grandeur: string; obligatoire: boolean; responsable: string;
  zone: string; fait: boolean;
}
export interface Plan { rows: PlanRow[]; quadrants: { nom: string; sous_titre: string }[]; briefing: string; scores: Record<string, number>; catalogue: number }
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
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...init });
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
  ppe: async (id: string, file?: File) => {
    const fd = new FormData();
    if (file) fd.append("file", file);
    const r = await fetch(`/api/sites/${id}/vision/ppe`, { method: "POST", body: fd });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? "Analyse indisponible");
    return r.json() as Promise<{ avec_casque: number; sans_casque: number; taux_conformite: number | null; image: string;
      detections: { label: string; conf: number; missing: boolean }[] }>;
  },
};
