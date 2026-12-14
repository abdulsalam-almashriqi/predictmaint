import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "./layout/AppLayout";
import OverviewPage from "./pages/OverviewPage";
import AssetsPage from "./pages/AssetsPage";
import AlarmsPage from "./pages/AlarmsPage";

function PlaceholderPage({
  title,
  description
}: {
  title: string;
  description: string;
}) {
  return (
    <section className="panel p-6">
      <h1 className="text-xl font-semibold text-white">{title}</h1>
      <p className="mt-3 text-sm text-slate-400">{description}</p>
      <div className="mt-8 rounded-xl border border-dashed border-industrial-border p-10 text-center">
        <p className="text-sm text-slate-400">
          This module is being implemented.
        </p>
      </div>
    </section>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<Navigate to="/overview" replace />} />
          <Route path="/overview" element={<OverviewPage />} />
          <Route path="/assets" element={<AssetsPage />} />
          <Route path="/alarms" element={<AlarmsPage />} />

          <Route
            path="/maintenance"
            element={
              <PlaceholderPage
                title="Maintenance"
                description="Maintenance records and recommendations are not yet exposed by the current API."
              />
            }
          />

          <Route
            path="/simulation"
            element={
              <PlaceholderPage
                title="Simulation & Reports"
                description="Run equipment simulations and inspect generated reports."
              />
            }
          />

          <Route
            path="/settings"
            element={
              <PlaceholderPage
                title="Settings"
                description="System information and API configuration."
              />
            }
          />

          <Route path="*" element={<Navigate to="/overview" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
