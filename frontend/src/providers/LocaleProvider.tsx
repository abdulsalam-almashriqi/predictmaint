import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode
} from "react";

export type Locale = "en" | "ar";
export type Direction = "ltr" | "rtl";

const translations = {
  en: {
    productName: "PredictMaint",
    platformLabel: "INDUSTRIAL PLATFORM",
    workspace: "Workspace",
    operator: "Plant Operator",
    controlRoom: "Control room",
    plantOverview: "Plant Overview",
    assetMonitoring: "Asset Monitoring",
    alarmCenter: "Alarm Center",
    maintenance: "Maintenance",
    simulation: "Simulation & Reports",
    settings: "Settings",
    operationsOverview: "Operations Overview",
    overviewDescription:
      "Monitor equipment health and operational alarms across your plant.",
    totalAssets: "Total Assets",
    registeredEquipment: "Registered equipment",
    healthyAssets: "Healthy Assets",
    normalOperation: "Normal operation",
    warningAssets: "Warning Assets",
    needAttention: "Require monitoring",
    activeAlarms: "Active Alarms",
    unacknowledged: "Unacknowledged alarms",
    healthDistribution: "Equipment Health Distribution",
    healthSubtitle: "Operational status of registered equipment",
    operationalSummary: "Operational Summary",
    currentEquipmentState: "Current equipment state",
    healthy: "Healthy",
    warning: "Warning",
    critical: "Critical",
    offline: "Offline",
    standby: "Standby",
    unknown: "Unknown",
    other: "Other / Unknown",
    sensorTelemetry: "Sensor Telemetry",
    recentReadings: "Recent sensor readings",
    noReadings: "No sensor readings available",
    noReadingsHint:
      "Register equipment, configure tags and run a simulation.",
    recentAlarms: "Recent Alarms",
    latestAlarmRecords: "Latest alarm records",
    noAlarms: "No alarms recorded",
    newAlarmsHint: "New alarms will appear here.",
    equipmentFleet: "Equipment Fleet",
    equipmentStatusSummary: "Current status of registered equipment",
    equipmentRequiringAttention: "Equipment Requiring Attention",
    attentionListHint: "Highest-priority equipment needing operator review",
    noEquipmentNeedsAttention: "No equipment currently requires attention",
    viewAllEquipment: "View all equipment",
    viewAllAlarms: "View all alarms",
    registeredAssets: "Registered industrial assets",
    noEquipment: "No equipment has been registered yet.",
    noEquipmentHint:
      "Add assets through the PredictMaint API to see them here.",
    demoMode: "Demo mode",
    demoWarning:
      "Sample data is displayed because the PredictMaint API is unreachable. No live plant data is shown.",
    backendConnected: "Connected to backend",
    backendUnavailable: "Backend unavailable",
    lastUpdated: "Last updated",
    refreshingEvery: "Refresh interval",
    samples: "samples",
    assets: "assets",
    area: "Area",
    class: "Class",
    criticality: "Criticality",
    notSpecified: "Not specified",
    priority: "Priority",
    state: "State",
    sensor: "Sensor",
    loading: "Loading plant overview...",
    dataUnavailable: "Dashboard data is unavailable.",
    workspacePath: "Industrial operations",
    version: "v1.0",
    language: "Language",
    english: "English",
    arabic: "العربية",
    acknowledged: "Acknowledged",
    cleared: "Cleared",
    active: "Active"
  },
  ar: {
    productName: "PredictMaint",
    platformLabel: "منصة صناعية",
    workspace: "مساحة العمل",
    operator: "مشغّل المصنع",
    controlRoom: "غرفة التحكم",
    plantOverview: "نظرة عامة على المصنع",
    assetMonitoring: "مراقبة المعدات",
    alarmCenter: "مركز الإنذارات",
    maintenance: "الصيانة",
    simulation: "المحاكاة والتقارير",
    settings: "الإعدادات",
    operationsOverview: "نظرة عامة على التشغيل",
    overviewDescription:
      "مراقبة حالة المعدات والإنذارات التشغيلية في المصنع.",
    totalAssets: "إجمالي المعدات",
    registeredEquipment: "المعدات المسجلة",
    healthyAssets: "المعدات السليمة",
    normalOperation: "تشغيل طبيعي",
    warningAssets: "معدات تحذيرية",
    needAttention: "تحتاج إلى متابعة",
    activeAlarms: "الإنذارات النشطة",
    unacknowledged: "إنذارات لم يتم تأكيدها",
    healthDistribution: "توزيع الحالة التشغيلية للمعدات",
    healthSubtitle: "حالة المعدات المسجلة في النظام",
    operationalSummary: "ملخص التشغيل",
    currentEquipmentState: "الحالة الحالية للمعدات",
    healthy: "سليم",
    warning: "تحذير",
    critical: "حرج",
    offline: "غير متصل",
    standby: "استعداد",
    unknown: "غير معروف",
    other: "أخرى / غير معروفة",
    sensorTelemetry: "قراءات الحساسات",
    recentReadings: "أحدث القراءات المسجلة",
    noReadings: "لا توجد قراءات حساسات متاحة",
    noReadingsHint:
      "سجّل المعدات وأضف الحساسات ثم شغّل المحاكاة.",
    recentAlarms: "أحدث الإنذارات",
    latestAlarmRecords: "أحدث سجلات الإنذار",
    noAlarms: "لا توجد إنذارات مسجلة",
    newAlarmsHint: "ستظهر الإنذارات الجديدة هنا.",
    equipmentFleet: "ملخص المعدات",
    equipmentStatusSummary: "الحالة الحالية للمعدات المسجلة",
    equipmentRequiringAttention: "معدات تحتاج إلى متابعة",
    attentionListHint: "المعدات الأعلى أولوية التي تتطلب مراجعة المشغّل",
    noEquipmentNeedsAttention: "لا توجد معدات تتطلب متابعة حاليًا",
    viewAllEquipment: "عرض جميع المعدات",
    viewAllAlarms: "عرض جميع الإنذارات",
    registeredAssets: "المعدات الصناعية المسجلة",
    noEquipment: "لم يتم تسجيل أي معدات حتى الآن.",
    noEquipmentHint:
      "أضف المعدات عبر واجهة PredictMaint API لتظهر هنا.",
    demoMode: "وضع تجريبي",
    demoWarning:
      "تعرض بيانات تجريبية لأن واجهة النظام غير متاحة. لا يتم عرض بيانات مصنع حية.",
    backendConnected: "متصل بالخادم",
    backendUnavailable: "الخادم غير متاح",
    lastUpdated: "آخر تحديث",
    refreshingEvery: "فترة التحديث",
    samples: "عينة",
    assets: "معدات",
    area: "المنطقة",
    class: "الفئة",
    criticality: "الأهمية",
    notSpecified: "غير محدد",
    priority: "الأولوية",
    state: "الحالة",
    sensor: "الحساس",
    loading: "جارٍ تحميل بيانات المصنع...",
    dataUnavailable: "بيانات لوحة المراقبة غير متاحة.",
    workspacePath: "العمليات الصناعية",
    version: "الإصدار 1.0",
    language: "اللغة",
    english: "English",
    arabic: "العربية",
    acknowledged: "تم التأكيد",
    cleared: "تم الإغلاق",
    active: "نشط"
  }
} as const;

export type TranslationKey = keyof typeof translations.en;

interface LocaleContextValue {
  locale: Locale;
  direction: Direction;
  t: (key: TranslationKey) => string;
  setLocale: (locale: Locale) => void;
}

const LocaleContext = createContext<LocaleContextValue | null>(null);

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>(() => {
    const saved = window.localStorage.getItem("predictmaint-locale");
    return saved === "ar" ? "ar" : "en";
  });

  const direction: Direction = locale === "ar" ? "rtl" : "ltr";

  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = direction;
    document.documentElement.dataset.locale = locale;
    window.localStorage.setItem("predictmaint-locale", locale);
  }, [locale, direction]);

  const value = useMemo<LocaleContextValue>(
    () => ({
      locale,
      direction,
      setLocale,
      t: (key) => translations[locale][key]
    }),
    [locale, direction]
  );

  return (
    <LocaleContext.Provider value={value}>
      {children}
    </LocaleContext.Provider>
  );
}

export function useLocale() {
  const context = useContext(LocaleContext);

  if (!context) {
    throw new Error("useLocale must be used inside LocaleProvider");
  }

  return context;
}
