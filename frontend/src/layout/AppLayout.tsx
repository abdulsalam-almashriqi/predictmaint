import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Activity,
  LayoutDashboard,
  Cpu,
  Bell,
  Wrench,
  FlaskConical,
  Settings,
  Menu,
  X,
  Languages
} from "lucide-react";
import { useLocale } from "../providers/LocaleProvider";
import type { TranslationKey } from "../providers/LocaleProvider";

const navigation: {
  label: TranslationKey;
  path: string;
  icon: typeof LayoutDashboard;
}[] = [
  { label: "plantOverview", path: "/overview", icon: LayoutDashboard },
  { label: "assetMonitoring", path: "/assets", icon: Cpu },
  { label: "alarmCenter", path: "/alarms", icon: Bell },
  { label: "maintenance", path: "/maintenance", icon: Wrench },
  { label: "simulation", path: "/simulation", icon: FlaskConical },
  { label: "settings", path: "/settings", icon: Settings }
];

export default function AppLayout() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const location = useLocation();
  const { locale, direction, setLocale, t } = useLocale();
  const isRtl = direction === "rtl";

  const currentPage =
    navigation.find((item) => item.path === location.pathname)?.label;

  const sidebarPosition = isRtl ? "right-0" : "left-0";
  const sidebarHidden = isRtl
    ? "translate-x-full"
    : "-translate-x-full";

  return (
    <div
      dir={direction}
      className="min-h-screen bg-industrial-bg text-industrial-text"
    >
      <aside
        className={`fixed inset-y-0 ${sidebarPosition} z-40 flex w-64 flex-col ${
          isRtl ? "border-l" : "border-r"
        } border-industrial-border bg-[#131F29] transition-transform lg:translate-x-0 ${
          mobileMenuOpen ? "translate-x-0" : sidebarHidden
        }`}
      >
        <div className="flex h-[76px] items-center gap-3 border-b border-industrial-border px-6">
          <div className="rounded-xl bg-emerald-400/10 p-2 text-emerald-400">
            <Activity size={22} />
          </div>

          <div className="min-w-0">
            <p className="text-base font-bold tracking-wide text-white">
              PredictMaint
            </p>
            <p className="text-[10px] tracking-[0.12em] text-slate-500">
              {t("platformLabel")}
            </p>
          </div>

          <button
            className="text-slate-400 lg:hidden"
            style={{ marginInlineStart: "auto" }}
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close menu"
          >
            <X size={19} />
          </button>
        </div>

        <nav className="flex-1 space-y-1 px-4 py-6">
          <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[0.15em] text-slate-600">
            {t("workspace")}
          </p>

          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `${isActive ? "nav-active" : "nav-item"} w-full`
                }
              >
                <Icon size={17} />
                <span>{t(item.label)}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-industrial-border p-4">
          <div className="rounded-xl bg-industrial-elevated p-3">
            <p className="text-xs font-medium text-slate-200">
              {t("operator")}
            </p>
            <p className="mt-1 text-[10px] text-slate-500">
              {t("controlRoom")}
            </p>
          </div>
        </div>
      </aside>

      {mobileMenuOpen && (
        <button
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
          aria-label="Close navigation overlay"
        />
      )}

      <main
        className={`min-h-screen min-w-0 w-full ${
          isRtl ? "lg:pr-64" : "lg:pl-64"
        }`}
      >
        <header className="sticky top-0 z-20 flex h-[76px] items-center justify-between gap-3 border-b border-industrial-border bg-[#101820]/95 px-4 backdrop-blur-xl sm:px-7">
          <div className="flex min-w-0 items-center gap-3">
            <button
              className="shrink-0 text-slate-400 lg:hidden"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open menu"
            >
              <Menu size={21} />
            </button>

            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-white">
                {currentPage ? t(currentPage) : t("productName")}
              </p>
              <p className="mt-1 truncate text-[11px] text-slate-500">
                {t("workspacePath")} / PredictMaint
              </p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setLocale(locale === "en" ? "ar" : "en")}
              className="inline-flex items-center gap-2 rounded-lg border border-industrial-border px-3 py-2 text-xs text-slate-300 transition hover:bg-white/5"
              aria-label={t("language")}
              title={t("language")}
            >
              <Languages size={15} />
              <span>{locale === "en" ? "العربية" : "English"}</span>
            </button>

            <span className="hidden text-[11px] text-slate-500 sm:inline">
              PredictMaint · v1.0
            </span>
          </div>
        </header>

        <div className="mx-auto w-full min-w-0 max-w-[1600px] p-4 sm:p-7">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
