import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { api, type Alert, type Point, type SiteDetail, type SiteSummary } from "./api";
import { speak } from "./voice";

type User = { email: string; nom: string; entreprise: string };

interface Ctx {
  user: User | null;
  login: (u: User) => void;
  logout: () => void;
  sites: SiteSummary[];
  siteId: string;
  setSiteId: (id: string) => void;
  site: SiteDetail | null;
  points: Point[];
  alerts: Alert[];
  refresh: () => Promise<void>;
  reloadSites: () => Promise<void>;
  voice: boolean;
  setVoice: (v: boolean) => void;
}

const AppCtx = createContext<Ctx | null>(null);

function load<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem(key);
    return v ? (JSON.parse(v) as T) : fallback;
  } catch {
    return fallback;
  }
}
function save(key: string, v: unknown) {
  try {
    if (v === null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(v));
  } catch { /* stockage indisponible */ }
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => load("safeai.user", null));
  const [sites, setSites] = useState<SiteSummary[]>([]);
  const [siteId, setSiteIdState] = useState<string>(() => load("safeai.site", "al-amal"));
  const [site, setSite] = useState<SiteDetail | null>(null);
  const [points, setPoints] = useState<Point[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [voice, setVoiceState] = useState<boolean>(() => load("safeai.voice", false));
  const spoken = useRef<Set<string>>(new Set());

  const refresh = useCallback(async () => {
    const [s, p, a] = await Promise.all([api.site(siteId), api.points(siteId), api.alerts(siteId)]);
    setSite(s);
    setPoints(p);
    setAlerts(a);
  }, [siteId]);

  // Session : vérifiée au démarrage, et fermée si l'API répond 401 (serveur redémarré, session expirée).
  useEffect(() => {
    const out = () => { setUser(null); save("safeai.user", null); };
    window.addEventListener("safeai:session-expiree", out);
    if (user) api.me().catch(() => undefined);
    return () => window.removeEventListener("safeai:session-expiree", out);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const reloadSites = useCallback(async () => { setSites(await api.sites()); }, []);
  useEffect(() => {
    if (!user) return;
    reloadSites().catch(() => undefined);
  }, [user, reloadSites]);

  useEffect(() => {
    if (!user) return;
    setSite(null);
    refresh().catch(() => undefined);
    const t = window.setInterval(() => refresh().catch(() => undefined), 30000);
    return () => window.clearInterval(t);
  }, [user, refresh]);

  // Voix : lit une seule fois chaque nouvelle alerte urgente non lue.
  useEffect(() => {
    if (!voice) return;
    const fresh = alerts.filter((a) => a.niveau === "urgent" && !a.lu && !spoken.current.has(a.id));
    if (fresh.length) {
      fresh.forEach((a) => spoken.current.add(a.id));
      speak(fresh.slice(0, 3).map((a) => `Attention. ${a.titre}. ${a.conseil}`));
    }
  }, [alerts, voice]);

  const value: Ctx = {
    user,
    login: (u) => { setUser(u); save("safeai.user", u); },
    logout: () => { api.logout().catch(() => undefined); setUser(null); save("safeai.user", null); },
    sites, siteId,
    setSiteId: (id) => { setSiteIdState(id); save("safeai.site", id); },
    site, points, alerts, refresh, reloadSites, voice,
    setVoice: (v) => { setVoiceState(v); save("safeai.voice", v); if (v) speak("Voix activée. Les alertes urgentes seront lues."); },
  };
  return <AppCtx.Provider value={value}>{children}</AppCtx.Provider>;
}

export function useApp() {
  const c = useContext(AppCtx);
  if (!c) throw new Error("useApp hors AppProvider");
  return c;
}
