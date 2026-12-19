import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { useApp } from "./lib/store";
import Alerts from "./pages/Alerts";
import Dashboard from "./pages/Dashboard";
import Devices from "./pages/Devices";
import Login from "./pages/Login";
import PointPage from "./pages/PointPage";
import Portfolio from "./pages/Portfolio";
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
        <Route path="jumeau" element={<Twin />} />
        <Route path="plan-chantier" element={<SitePlan />} />
        <Route path="point/:n" element={<PointPage />} />
        <Route path="alertes" element={<Alerts />} />
        <Route path="analyse-ia" element={<Vision />} />
        <Route path="meteo" element={<WeatherPage />} />
        <Route path="prevention" element={<Prevention />} />
        <Route path="appareils" element={<Devices />} />
        <Route path="portefeuille" element={<Portfolio />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
