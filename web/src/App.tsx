import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { useApp } from "./lib/store";
import Alerts from "./pages/Alerts";
import BriefingPage from "./pages/BriefingPage";
import FicheChantier from "./pages/FicheChantier";
import NearMisses from "./pages/NearMisses";
import Reports from "./pages/Reports";
import Dashboard from "./pages/Dashboard";
import Devices from "./pages/Devices";
import Login from "./pages/Login";
import PointPage from "./pages/PointPage";
import ModelTest from "./pages/ModelTest";
import Prevention from "./pages/Prevention";
import SitePlan from "./pages/SitePlan";
import Twin from "./pages/Twin";
import Vision from "./pages/Vision";
import WeatherPage from "./pages/WeatherPage";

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
