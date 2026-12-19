import clsx from "clsx";
import {
  Bell, Box, Building2, Camera, ChevronDown, ClipboardCheck, CloudSun, Cpu, FileBarChart2, FileText, FlaskConical, Megaphone,
  LayoutDashboard, LogOut, Map, Menu, Plus, Radio, TriangleAlert, Volume2, VolumeX, X,
} from "lucide-react";
import { Suspense, useEffect, useRef, useState, type ReactNode } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import type { Alert, Health } from "../lib/api";
import { api } from "../lib/api";
import { ago } from "../lib/status";
import { useApp } from "../lib/store";
import { speak } from "../lib/voice";
import { LevelBadge, Skeleton } from "./ui";

type NavItem = { to: string; label: string; icon: ReactNode };

const NAV: { title?: string; items: NavItem[] }[] = [
  {
    title: "Pilotage",
    items: [
      { to: "/", label: "Tableau de bord", icon: <LayoutDashboard size={19} /> },
      { to: "/fiche", label: "Fiche chantier", icon: <FileText size={19} /> },
      { to: "/prevention", label: "Plan de prévention", icon: <ClipboardCheck size={19} /> },
      { to: "/briefing", label: "Briefing du matin", icon: <Megaphone size={19} /> },
    ],
  },
  {
    title: "Surveillance",
    items: [
      { to: "/constats", label: "Caméras et constats", icon: <Camera size={19} /> },
      { to: "/presque-accidents", label: "Presque-accidents", icon: <TriangleAlert size={19} /> },
      { to: "/alertes", label: "Alertes", icon: <Bell size={19} /> },
      { to: "/meteo", label: "Météo & vent", icon: <CloudSun size={19} /> },
    ],
  },
  {
    title: "Chantier",
    items: [
      { to: "/3d-chantier", label: "3D du chantier", icon: <Box size={19} /> },
      { to: "/plan-chantier", label: "Plan interactif", icon: <Map size={19} /> },
      { to: "/appareils", label: "Appareils", icon: <Radio size={19} /> },
    ],
  },
  {
    title: "Gestion",
    items: [
      { to: "/rapports", label: "Rapports", icon: <FileBarChart2 size={19} /> },
      { to: "/test-modele", label: "Test du modèle", icon: <FlaskConical size={19} /> },
    ],
  },
];

const TITLES: Record<string, string> = {
  "/": "Tableau de bord", "/fiche": "Fiche chantier", "/prevention": "Plan de prévention", "/briefing": "Briefing du matin",
  "/constats": "Caméras et constats", "/presque-accidents": "Presque-accidents", "/alertes": "Alertes", "/meteo": "Météo & vent",
  "/3d-chantier": "3D du chantier", "/plan-chantier": "Plan interactif", "/appareils": "Appareils", "/rapports": "Rapports",
  "/test-modele": "Test du modèle",
};

function OnSite() {
  const [h, setH] = useState<Health | null>(null);
  useEffect(() => { api.health().then(setH).catch(() => undefined); }, []);
  return (
    <div className="rounded-xl px-3 py-2 text-[0.78rem] leading-relaxed text-night-300">
      <div className="flex items-center gap-2 font-semibold text-night-100">
        <span className={clsx("h-2 w-2 rounded-full", h ? "bg-emerald-400" : "bg-night-400")} />
        <Cpu size={14} />PC IA sur place{h?.hors_ligne ? " · hors ligne" : ""}
      </div>
      <div>Images effacées après analyse{h ? ` · v${h.version}` : ""}</div>
      {h?.llm && <div>IA générative locale branchée</div>}
    </div>
  );
}

function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { user, logout } = useApp();
  return (
    <>
    {open && <div className="fixed inset-0 z-30 bg-night-950/50 lg:hidden" onClick={onClose} aria-hidden />}
    <aside className={clsx("no-print fixed inset-y-0 left-0 z-40 flex w-[270px] flex-col bg-night-900 text-night-100 transition-transform lg:translate-x-0",
      open ? "translate-x-0 shadow-2xl" : "-translate-x-full")} aria-label="Menu principal">
      <div className="flex items-center justify-between px-5 pb-5 pt-5">
        <Link to="/" onClick={onClose}><img src="/logo_light.png" alt="SafeAI" className="h-11 w-auto" /></Link>
        <button onClick={onClose} className="rounded-lg p-1.5 text-night-300 hover:bg-white/10 lg:hidden" aria-label="Fermer le menu"><X size={20} /></button>
      </div>
      <div className="-mt-3 px-5 pb-4 text-[0.8rem] leading-snug text-night-300">Voir, prédire, agir · le chef décide</div>
      <nav className="scrollbar-thin flex-1 overflow-y-auto px-3">
        {NAV.map((g, i) => (
          <div key={i} className="mb-3">
            {g.title && <div className="px-3 pb-1.5 pt-3 text-[0.7rem] font-bold uppercase tracking-[0.12em] text-night-400">{g.title}</div>}
            {g.items.map((it) => (
              <NavLink
                key={it.to}
                to={it.to}
                end={it.to === "/"}
                onClick={onClose}
                className={({ isActive }) =>
                  clsx(
                    "relative mb-0.5 flex items-center gap-3 rounded-xl px-3 py-2.5 text-[0.95rem] transition",
                    isActive ? "bg-white/10 font-semibold text-white" : "text-night-200 hover:bg-white/5 hover:text-white",
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive && <span className="absolute left-0 top-2 bottom-2 w-1 rounded-r bg-brand-500" />}
                    <span className={isActive ? "text-brand-400" : "text-night-300"}>{it.icon}</span>
                    {it.label}
                  </>
                )}
              </NavLink>
            ))}
          </div>
        ))}
      </nav>
      <div className="border-t border-white/10 px-3 py-3">
        <OnSite />
        <div className="mt-2 flex items-center gap-3 rounded-xl bg-white/5 px-3 py-2.5">
          <div className="grid h-9 w-9 place-items-center rounded-full bg-brand-500 font-bold text-white">
            {(user?.nom ?? "R").slice(0, 1)}
          </div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-sm font-semibold text-white">{user?.entreprise}</div>
            <div className="truncate text-xs text-night-300">{user?.nom}</div>
          </div>
          <button onClick={logout} className="rounded-lg p-1.5 text-night-300 hover:bg-white/10 hover:text-white" title="Se déconnecter">
            <LogOut size={17} />
          </button>
        </div>
      </div>
    </aside>
    </>
  );
}

function SitePicker() {
  const { sites, siteId, setSiteId, site } = useApp();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const h = (e: MouseEvent) => ref.current && !ref.current.contains(e.target as Node) && setOpen(false);
    document.addEventListener("mousedown", h);
    return () => document.removeEventListener("mousedown", h);
  }, []);
  return (
    <div ref={ref} className="relative">
      <button onClick={() => setOpen(!open)} className="flex max-w-full items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-[0.9rem] font-semibold text-slate-800 shadow-card hover:border-slate-300 sm:px-4 sm:text-[0.95rem]">
        <Building2 size={18} className="text-brand-500" />
        <span className="max-w-[170px] truncate sm:max-w-[300px]">{site ? <>{site.nom}<span className="hidden sm:inline"> — {site.ville}</span></> : "…"}</span>
        <ChevronDown size={16} className="text-slate-400" />
      </button>
      {open && (
        <div className="absolute left-0 top-12 z-40 w-[min(20rem,calc(100vw-2rem))] rounded-2xl border border-slate-200 bg-white p-2 shadow-lift">
          {sites.map((s) => (
            <button key={s.id} onClick={() => { setSiteId(s.id); setOpen(false); }}
              className={clsx("flex w-full items-start gap-3 rounded-xl px-3 py-2.5 text-left hover:bg-slate-50", s.id === siteId && "bg-slate-50")}>
              <Building2 size={18} className="mt-0.5 text-slate-400" />
              <div className="flex-1">
                <div className="text-sm font-semibold text-slate-800">{s.nom}</div>
                <div className="text-xs text-slate-500">{s.description}</div>
              </div>
              {s.danger > 0 && <span className="chip bg-red-50 text-red-700">{s.danger}</span>}
            </button>
          ))}
          <Link to="/fiche" onClick={() => setOpen(false)} className="mt-1 flex items-center gap-2 rounded-xl border-t border-slate-100 px-3 py-2.5 text-sm font-semibold text-brand-600 hover:bg-slate-50">
            <Plus size={16} />Nouveau chantier
          </Link>
        </div>
      )}
    </div>
  );
}

function AlertCard({ a, onOpen }: { a: Alert; onOpen: () => void }) {
  const border = a.niveau === "urgent" ? "border-l-red-500" : a.niveau === "attention" ? "border-l-amber-400" : "border-l-violet-400";
  const iconBg = a.niveau === "urgent" ? "bg-red-600" : a.niveau === "attention" ? "bg-amber-500" : "bg-violet-500";
  return (
    <div className={clsx("rounded-2xl border border-l-4 border-slate-200 bg-white p-4 shadow-card", border, a.lu && "opacity-70")}>
      <div className="flex gap-3">
        <span className={clsx("grid h-9 w-9 shrink-0 place-items-center rounded-full font-bold text-white", iconBg)}>!</span>
        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-2">
            <LevelBadge niveau={a.niveau} />
            {!a.lu && <span className="h-2.5 w-2.5 rounded-full bg-emerald-600" title="Non lue" />}
          </div>
          <div className="mt-1.5 font-semibold leading-snug text-slate-900">{a.titre}</div>
          <p className="mt-1 text-[0.92rem] text-slate-600">{a.conseil}</p>
          <div className="mt-1.5 text-xs text-slate-500">{ago(a.date)} · {a.lieu}</div>
          <div className="mt-3 flex gap-2">
            {a.point != null && <button onClick={onOpen} className="btn-dark py-1.5">Voir le point</button>}
            <button onClick={() => speak(`${a.titre}. ${a.conseil}`)} className="btn-ghost py-1.5"><Volume2 size={16} />Écouter</button>
          </div>
        </div>
      </div>
    </div>
  );
}

function AlertsPanel({ onClose }: { onClose: () => void }) {
  const { alerts, siteId, refresh, voice, setVoice } = useApp();
  const nav = useNavigate();
  const unread = alerts.filter((a) => !a.lu).length;
  return (
    <div className="fixed inset-x-2 top-[64px] z-40 flex max-h-[calc(100vh-80px)] flex-col sm:left-auto sm:right-4 sm:w-[420px] lg:top-[72px] rounded-2xl border border-slate-200 bg-[#f7f8fa] shadow-lift">
      <div className="flex items-start justify-between gap-3 rounded-t-2xl bg-white px-5 py-4">
        <div>
          <div className="font-display text-lg font-bold text-slate-900">Alertes à traiter</div>
          <div className="text-sm text-slate-500">{unread} non lue{unread > 1 ? "s" : ""}</div>
        </div>
        <div className="flex flex-col items-end gap-2">
          <div className="flex items-center gap-2">
            <button onClick={async () => { await api.readAll(siteId); refresh(); }} className="text-sm font-semibold text-slate-600 hover:text-slate-900">Tout marquer comme lu</button>
            <button onClick={onClose} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"><X size={18} /></button>
          </div>
          <button onClick={() => setVoice(!voice)} className={clsx("btn rounded-full border py-1.5", voice ? "border-emerald-300 bg-emerald-50 text-emerald-800" : "border-slate-300 bg-white text-slate-700")}>
            {voice ? <Volume2 size={16} /> : <VolumeX size={16} />}{voice ? "Voix activée" : "Activer la voix"}
          </button>
        </div>
      </div>
      <div className="panel-scroll flex-1 space-y-3 overflow-y-auto p-3">
        {alerts.length === 0 && <div className="p-6 text-center text-sm text-slate-500">Aucune alerte.</div>}
        {alerts.map((a) => (
          <AlertCard key={a.id} a={a} onOpen={async () => {
            await api.readAlert(a.id);
            refresh();
            onClose();
            nav(`/point/${a.point}`);
          }} />
        ))}
      </div>
    </div>
  );
}

export default function Layout() {
  const { alerts } = useApp();
  const [panel, setPanel] = useState(false);
  const [menu, setMenu] = useState(false);
  const loc = useLocation();
  const unread = alerts.filter((a) => !a.lu).length;
  const title = TITLES[loc.pathname] ?? (loc.pathname.startsWith("/point/") ? "Fiche du point" : "");
  useEffect(() => { setPanel(false); setMenu(false); window.scrollTo(0, 0); }, [loc.pathname]);
  useEffect(() => { document.title = title ? `${title} · SafeAI` : "SafeAI"; }, [title]);
  return (
    <div className="min-h-screen">
      <Sidebar open={menu} onClose={() => setMenu(false)} />
      <div className="lg:pl-[270px]">
        <header className="no-print sticky top-0 z-20 flex h-[60px] items-center gap-2 border-b border-slate-200/70 bg-[#f3f5f8]/90 px-3 backdrop-blur sm:gap-4 sm:px-5 lg:h-[68px] lg:px-8">
          <button onClick={() => setMenu(true)} className="grid h-10 w-10 shrink-0 place-items-center rounded-xl text-slate-700 hover:bg-white lg:hidden" aria-label="Ouvrir le menu"><Menu size={22} /></button>
          <div className="hidden text-[1.02rem] text-slate-500 xl:block">SafeAI <span className="mx-1.5 text-slate-300">/</span><span className="font-semibold text-slate-900">{title}</span></div>
          <div className="min-w-0"><SitePicker /></div>
          <div className="flex-1" />
          <span className="chip hidden bg-site-100 px-3 py-1 text-site-700 ring-1 ring-site-300 md:inline-flex" title="Chantiers, photos et incidents d'exemple : aucun capteur réel ni chantier connecté">
            Scénario simulé · démo
          </span>
          <button onClick={() => setPanel(!panel)} className="relative grid h-11 w-11 place-items-center rounded-full border border-slate-200 bg-white shadow-card hover:bg-slate-50" aria-label="Alertes">
            <Bell size={20} className="text-slate-700" />
            {unread > 0 && <span className="absolute -right-1 -top-1 grid h-5 min-w-5 place-items-center rounded-full bg-brand-500 px-1 text-[0.7rem] font-bold text-white">{unread}</span>}
          </button>
        </header>
        {panel && <AlertsPanel onClose={() => setPanel(false)} />}
        <main className="px-4 py-5 sm:px-6 lg:px-8 lg:py-6">
          <Suspense fallback={<div className="grid gap-4"><Skeleton className="h-24" /><Skeleton className="h-72" /></div>}><Outlet /></Suspense>
        </main>
      </div>
    </div>
  );
}

