import clsx from "clsx";
import { Camera, Check, CircleSlash, EyeOff, HardHat, ImageUp, ListChecks, ScanSearch, ShieldCheck, Shirt, Timer, Trash2, TriangleAlert, Video, VideoOff, Wrench } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Card, PageHeader, StatCard, StatusPill } from "../components/ui";
import { api, type Checklist, type Constat } from "../lib/api";
import { fmtDate } from "../lib/status";
import { useApp } from "../lib/store";

type Result = Awaited<ReturnType<typeof api.ppe>>;

function Webcam({ onShot }: { onShot: (b: Blob, url: string) => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const [on, setOn] = useState(false);
  const [err, setErr] = useState("");
  const stop = () => {
    (video.current?.srcObject as MediaStream | null)?.getTracks().forEach((t) => t.stop());
    setOn(false);
  };
  useEffect(() => stop, []);
  const start = async () => {
    setErr("");
    try {
      const s = await navigator.mediaDevices.getUserMedia({ video: { width: 1280, height: 720 } });
      if (video.current) { video.current.srcObject = s; await video.current.play(); }
      setOn(true);
    } catch { setErr("Webcam indisponible : autorisez la caméra dans le navigateur."); }
  };
  const shoot = () => {
    const v = video.current;
    if (!v) return;
    const c = document.createElement("canvas");
    c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext("2d")!.drawImage(v, 0, 0);
    c.toBlob((b) => b && onShot(b, c.toDataURL("image/jpeg", 0.85)), "image/jpeg", 0.85);
  };
  return (
    <div>
      <div className={clsx("relative overflow-hidden rounded-xl bg-night-900", !on && "hidden")}>
        <video ref={video} muted playsInline className="w-full" />
        <span className="absolute left-3 top-3 chip bg-red-600 text-white"><span className="h-2 w-2 animate-pulse rounded-full bg-white" />En direct · rien n'est enregistré</span>
      </div>
      <div className="mt-2 flex flex-wrap gap-2">
        {!on ? <button onClick={start} className="btn-ghost py-1.5"><Video size={16} />Webcam</button> : <>
          <button onClick={shoot} className="btn-dark py-1.5"><Camera size={16} />Prendre l'image et analyser</button>
          <button onClick={stop} className="btn-ghost py-1.5"><VideoOff size={16} />Couper</button>
        </>}
      </div>
      {err && <p className="mt-2 text-sm text-amber-700">{err}</p>}
    </div>
  );
}

const VERDICTS = [
  { v: "confirme", label: "Confirmé", icon: <Check size={14} /> },
  { v: "corrige", label: "Corrigé", icon: <Wrench size={14} /> },
  { v: "fausse_alerte", label: "Fausse détection", icon: <CircleSlash size={14} /> },
];

export default function Vision() {
  const { siteId, refresh, points } = useApp();
  const [file, setFile] = useState<Blob | null>(null);
  const [src, setSrc] = useState("photo envoyée");
  const [preview, setPreview] = useState("/chantier.png");
  const [res, setRes] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [hist, setHist] = useState<Constat[]>([]);
  const [ck, setCk] = useState<Checklist | null>(null);
  const reload = () => {
    api.constats(siteId).then(setHist).catch(() => undefined);
    api.checklist(siteId).then(setCk).catch(() => undefined);
  };
  useEffect(reload, [siteId]); // eslint-disable-line react-hooks/exhaustive-deps

  const run = async (blob?: Blob | null, source?: string) => {
    setBusy(true); setErr(""); setRes(null);
    try {
      setRes(await api.ppe(siteId, blob ?? undefined, source));
      refresh(); reload();
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };
  const verify = async (n: number, v: string) => { await api.verify(siteId, n, v); refresh(); reload(); };
  const pending = points.filter((p) => p.status !== "securise");

  return (
    <div>
      <PageHeader title="Caméras et constats" subtitle="Le drone et les caméras fixes repèrent ; le chef vérifie et valide chaque constat" />
      <div className="mb-5 flex flex-wrap gap-2 text-sm">
        <span className="chip bg-night-50 px-3 py-1 text-night-700"><EyeOff size={14} />Casques et gilets, pas les visages</span>
        <span className="chip bg-night-50 px-3 py-1 text-night-700"><Trash2 size={14} />Image analysée sur le PC puis effacée</span>
        <span className="chip bg-night-50 px-3 py-1 text-night-700"><ShieldCheck size={14} />Jamais pour sanctionner · cadre CNDP</span>
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1.35fr_1fr]">
        <div className="grid content-start gap-5">
          <Card title="Détection : personnes, casques, gilets" subtitle={res ? `${res.modele} · ${res.temps_ms} ms` : "Photo de démo, photo du chef ou webcam"}
            actions={<label className="btn-ghost cursor-pointer py-1.5"><ImageUp size={16} />Photo
              <input type="file" accept="image/png,image/jpeg" className="hidden" onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) { setFile(f); setSrc("photo du chef"); setPreview(URL.createObjectURL(f)); setRes(null); }
              }} /></label>}>
            <img src={res?.image ?? preview} className="w-full rounded-xl" alt="Image du chantier" />
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <button onClick={() => run(file, file ? src : undefined)} disabled={busy} className="btn-primary whitespace-nowrap"><ScanSearch size={16} />{busy ? "Analyse…" : "Analyser l'image"}</button>
              <span className="text-sm text-slate-500">Le détecteur signale, il ne certifie pas : une boîte autour d'un casque ne prouve pas qu'il est attaché.</span>
            </div>
            <div className="mt-4 border-t border-slate-100 pt-4">
              <Webcam onShot={(b, url) => { setFile(b); setSrc("webcam"); setPreview(url); run(b, "webcam"); }} />
            </div>
            {err && <div className="mt-3 rounded-xl bg-amber-50 p-3 text-sm text-amber-800">{err}</div>}
            {res && <div className="mt-3 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-800">Analyse en {res.temps_ms} ms. L'image n'a pas été enregistrée : seuls les comptages sont gardés.</div>}
          </Card>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <StatCard label="Personnes" value={res ? res.personnes : "—"} icon={<ScanSearch size={18} />} tone="#2f528a" />
            <StatCard label="Sans casque" value={res ? res.sans_casque : "—"} icon={<HardHat size={18} />} tone="#d92d20" sub={res ? `${res.avec_casque} avec casque` : ""} />
            <StatCard label="Sans gilet" value={res ? res.sans_gilet : "—"} icon={<Shirt size={18} />} tone="#c98a00" sub={res ? `${res.avec_gilet} avec gilet` : ""} />
            <StatCard label="Temps d'alerte" value={res ? res.temps_ms : "—"} unit={res ? "ms" : ""} icon={<Timer size={18} />} tone="#2e9d46" sub="détection sur le PC" />
          </div>
        </div>

        <div className="grid content-start gap-5">
          <Card title="Constats à valider" subtitle="Le chef confirme, note la correction ou signale une fausse détection">
            <ul className="divide-y divide-slate-100">
              {pending.length === 0 && <li className="py-3 text-sm text-slate-500">Aucun constat en attente.</li>}
              {pending.map((p) => (
                <li key={p.n} className="py-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <Link to={`/point/${p.n}`} className="min-w-0 text-sm hover:text-brand-600"><b>n°{p.n}</b> · {p.title}<span className="block text-xs text-slate-400">{p.source} · {p.label}</span></Link>
                    <StatusPill status={p.status} small />
                  </div>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {VERDICTS.map((v) => (
                      <button key={v.v} onClick={() => verify(p.n, v.v)} className={clsx("chip border px-2 py-0.5", p.verification?.verdict === v.v ? "border-night-700 bg-night-700 text-white" : "border-slate-200 bg-white text-slate-600 hover:border-slate-300")}>{v.icon}{v.label}</button>
                    ))}
                  </div>
                </li>
              ))}
            </ul>
          </Card>
          {ck && (
            <Card title="Checklist du jour" subtitle={`Préparée automatiquement · ${ck.doublons_regroupes} constat${ck.doublons_regroupes > 1 ? "s" : ""} en double regroupé${ck.doublons_regroupes > 1 ? "s" : ""} · une personne habilitée valide`}>
              <ul className="space-y-1.5 text-sm">
                {ck.constats.map((c) => (
                  <li key={c.code + c.zone} className="flex items-start gap-2"><ListChecks size={15} className={clsx("mt-0.5 shrink-0", c.verifie ? "text-emerald-600" : "text-slate-400")} /><span className={c.verifie ? "text-slate-400 line-through" : "text-slate-700"}>Vérifier : {c.titre} <span className="text-xs text-slate-400">· {c.zone}</span></span></li>
                ))}
                {ck.relances.map((r) => (
                  <li key={r.code} className="flex items-start gap-2"><TriangleAlert size={15} className="mt-0.5 shrink-0 text-site-600" /><span className="text-slate-700">Relancer : {r.titre} <span className="text-xs text-slate-400">· {r.responsable}</span></span></li>
                ))}
              </ul>
            </Card>
          )}
          {ck && ck.non_verifie.length > 0 && (
            <div className="rounded-2xl border border-violet-200 bg-violet-50 p-4 text-sm text-violet-900">
              <b>Pas vu par les caméras ni le drone aujourd'hui :</b> {ck.non_verifie.join(" · ")}. Une absence d'alerte n'est pas une autorisation : ces zones restent à contrôler sur place.
            </div>
          )}
          {hist.length > 0 && (
            <Card title="Dernières analyses" subtitle="Comptages seulement">
              <ul className="space-y-1.5 text-sm">
                {hist.slice(0, 5).map((h) => (
                  <li key={h.id} className="flex justify-between gap-2"><span className="text-slate-500">{fmtDate(h.a)} · {h.source}</span>
                    <span><b className={h.sans_casque ? "text-red-600" : "text-emerald-700"}>{h.sans_casque}</b> sans casque · <b className={h.sans_gilet ? "text-amber-600" : "text-emerald-700"}>{h.sans_gilet ?? 0}</b> sans gilet / {h.personnes}</span></li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
