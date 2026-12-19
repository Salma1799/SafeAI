import { LogIn } from "lucide-react";
import { useState } from "react";
import { api } from "../lib/api";
import { useApp } from "../lib/store";

export default function Login() {
  const { login } = useApp();
  const [email, setEmail] = useState("demo@safeai.ma");
  const [pwd, setPwd] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  return (
    <div className="grid grid-cols-1 min-h-screen lg:grid-cols-[1.15fr_1fr]">
      <div className="relative hidden overflow-hidden lg:block">
        <img src="/chantier.png" alt="" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-t from-night-950 via-night-950/40 to-transparent" />
        <div className="absolute bottom-0 left-0 right-0 p-12 text-white">
          <img src="/logo_light.png" alt="SafeAI" className="mb-6 h-14" />
          <div className="max-w-lg font-display text-[2.2rem] font-extrabold leading-tight">Le bon plan de sécurité, pour chaque chantier</div>
          <p className="mt-3 max-w-md text-night-100">Voir les risques avec les caméras et le drone, les prédire avec l'IA, et agir en commençant par l'urgent et le moins coûteux.</p>
        </div>
      </div>
      <div className="flex items-center justify-center bg-white p-8">
        <form className="w-full max-w-sm" onSubmit={async (e) => {
          e.preventDefault(); setBusy(true); setErr("");
          try { login((await api.login(email, pwd)).user); } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
        }}>
          <img src="/logo.png" alt="SafeAI" className="mb-8 h-14 lg:hidden" />
          <h1>Connexion</h1>
          <p className="mt-1 text-slate-500">Espace chef de chantier et responsable HSE</p>
          <label className="mt-8 block text-sm font-semibold text-slate-700">E-mail<input className="mt-1.5 w-full" value={email} onChange={(e) => setEmail(e.target.value)} /></label>
          <label className="mt-4 block text-sm font-semibold text-slate-700">Mot de passe<input type="password" className="mt-1.5 w-full" value={pwd} onChange={(e) => setPwd(e.target.value)} placeholder="••••••••" /></label>
          {err && <div className="mt-3 rounded-lg bg-red-50 p-2.5 text-sm text-red-700">{err}</div>}
          <button disabled={busy} className="btn-primary mt-6 w-full py-2.5"><LogIn size={17} />{busy ? "Connexion…" : "Se connecter"}</button>
          <div className="mt-6 rounded-xl bg-slate-50 p-3 text-sm text-slate-600">Compte de démonstration : <b>demo@safeai.ma</b> / <b>safeai-2026</b></div>
        </form>
      </div>
    </div>
  );
}
