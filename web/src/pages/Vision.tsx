import { HardHat, ImageUp, ScanSearch, ShieldCheck, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { Card, PageHeader, StatCard } from "../components/ui";
import { api } from "../lib/api";
import { useApp } from "../lib/store";

type Result = Awaited<ReturnType<typeof api.ppe>>;

export default function Vision() {
  const { siteId, refresh } = useApp();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("/chantier.png");
  const [res, setRes] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const run = async () => {
    setBusy(true); setErr(""); setRes(null);
    try {
      const r = await api.ppe(siteId, file ?? undefined);
      setRes(r);
      refresh();
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <div>
      <PageHeader title="Analyse IA caméras" subtitle="Repérer les personnes sans casque sur une image de caméra, du drone ou du téléphone du chef" />
      <div className="grid gap-5 xl:grid-cols-[1.4fr_1fr]">
        <Card title="Image analysée" subtitle={file ? file.name : "Photo de démonstration du chantier"}
          actions={<label className="btn-ghost cursor-pointer py-1.5"><ImageUp size={16} />Choisir une photo
            <input type="file" accept="image/png,image/jpeg" className="hidden" onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) { setFile(f); setPreview(URL.createObjectURL(f)); setRes(null); }
            }} /></label>}>
          <img src={res?.image ?? preview} className="w-full rounded-xl" alt="Image du chantier" />
          <div className="mt-4 flex items-center gap-3">
            <button onClick={run} disabled={busy} className="btn-primary"><ScanSearch size={16} />{busy ? "Analyse en cours…" : "Analyser les casques"}</button>
            <span className="text-sm text-slate-500">L'analyse tourne sur le PC du chantier : l'image n'est envoyée à aucun service.</span>
          </div>
          {err && <div className="mt-3 rounded-xl bg-amber-50 p-3 text-sm text-amber-800">{err}</div>}
        </Card>
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <StatCard label="Avec casque" value={res ? res.avec_casque : "—"} icon={<ShieldCheck size={19} />} tone="#2e9d46" sub="têtes détectées" />
            <StatCard label="Sans casque" value={res ? res.sans_casque : "—"} icon={<TriangleAlert size={19} />} tone="#d92d20" sub="à vérifier sur place" />
          </div>
          <StatCard label="Conformité casque" value={res?.taux_conformite != null ? Math.round(res.taux_conformite * 100) : "—"} unit={res?.taux_conformite != null ? "%" : ""}
            icon={<HardHat size={19} />} tone="#2f528a" pct={res?.taux_conformite != null ? res.taux_conformite * 100 : 0} sub="sur cette image" />
          <Card title="Comment ça marche">
            <ol className="list-decimal space-y-2 pl-5 text-sm text-slate-600">
              <li>Un modèle de détection d'objets (YOLOv8) repère les têtes avec et sans casque.</li>
              <li>S'il y a des têtes nues, une alerte urgente est créée et la mesure « contrôle des EPI » passe en <b>À faire aujourd'hui</b> dans le plan.</li>
              <li>Le chef de chantier vérifie toujours sur place : une absence de détection ne veut pas dire que tout va bien.</li>
            </ol>
            <p className="mt-3 text-xs text-slate-500">Modèle public keremberke/yolov8n-hard-hat-detection (mAP@0.5 = 0,836 annoncé par son auteur), pas encore évalué sur des chantiers marocains.</p>
          </Card>
        </div>
      </div>
    </div>
  );
}
