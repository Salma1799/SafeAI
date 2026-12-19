import { lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { useApp } from "./lib/store";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";

const Alerts = lazy(() => import("./pages/Alerts"));
const BriefingPage = lazy(() => import("./pages/BriefingPage"));
const FicheChantier = lazy(() => import("./pages/FicheChantier"));
const NearMisses = lazy(() => import("./pages/NearMisses"));
const Reports = lazy(() => import("./pages/Reports"));
const Devices = lazy(() => import("./pages/Devices"));
const PointPage = lazy(() => import("./pages/PointPage"));
const ModelTest = lazy(() => import("./pages/ModelTest"));
const Prevention = lazy(() => import("./pages/Prevention"));
const SitePlan = lazy(() => import("./pages/SitePlan"));
const Twin = lazy(() => import("./pages/Twin"));
const Vision = lazy(() => import("./pages/Vision"));
const WeatherPage = lazy(() => import("./pages/WeatherPage"));

export default function App() {
  const { user } = useApp();
  if (!user) return <Login />;
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="3d-chantier" element={<Twin />} />
        <Route path="jumeau" element={<Navigate to="/3d-chantier" replace />} />
        <Route path="plan-chantier" element={<SitePlan />} />
        <Route path="point/:n" element={<PointPage />} />
        <Route path="alertes" element={<Alerts />} />
        <Route path="constats" element={<Vision />} />
        <Route path="analyse-ia" element={<Navigate to="/constats" replace />} />
        <Route path="fiche" element={<FicheChantier />} />
        <Route path="briefing" element={<BriefingPage />} />
        <Route path="presque-accidents" element={<NearMisses />} />
        <Route path="rapports" element={<Reports />} />
        <Route path="meteo" element={<WeatherPage />} />
        <Route path="prevention" element={<Prevention />} />
        <Route path="appareils" element={<Devices />} />
        <Route path="test-modele" element={<ModelTest />} />
        <Route path="portefeuille" element={<Navigate to="/test-modele" replace />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
