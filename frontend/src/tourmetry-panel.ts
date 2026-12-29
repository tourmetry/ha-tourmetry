import {
  LitElement,
  css,
  html,
  nothing,
  svg,
  type PropertyValues,
} from "lit";

interface TourmetryPanelConfig {
  version?: string;
  repository?: string;
  [key: string]: unknown;
}

interface TourmetryPanelInfo {
  config?: TourmetryPanelConfig;
  [key: string]: unknown;
}

interface TourmetryHass {
  language?: string;
  locale?: { language?: string };
  user?: { name?: string };
  config?: { version?: string };
  callApi?: <T>(method: string, path: string) => Promise<T>;
}

interface VehicleRoleSummary {
  entity_id?: string;
  measurement?: string;
}

interface VehicleSummary {
  id: string;
  name: string;
  vehicle_type?: string;
  usable_battery_kwh?: number | null;
  tank_capacity_l?: number | null;
  roles?: Record<string, VehicleRoleSummary>;
}

interface VehiclesResponse {
  vehicles?: VehicleSummary[];
}

interface PreviewSample {
  timestamp: string;
  values: Record<string, number | string | null>;
}

interface PreviewRole {
  role: string;
  entity_id?: string;
  measurement?: string;
  fields?: string[];
  unit?: string | null;
  samples?: PreviewSample[];
  error?: string | null;
}

interface VehiclePreviewResponse {
  vehicle?: {
    id?: string;
    name?: string;
    vehicle_type?: string;
  };
  roles?: PreviewRole[];
  error?: string;
}

type Language = "de" | "en";

interface Milestone {
  id: string;
  title: string;
  text: string;
}

interface Copy {
  menuLabel: string;
  eyebrow: string;
  heroTitle: string;
  heroLead: string;
  statusPill: string;
  statusPillError: string;
  builtTitle: string;
  builtItems: string[];
  nextTitle: string;
  milestones: Milestone[];
  vehiclesTitle: string;
  vehiclesEmpty: string;
  mappedEntities: (count: number) => string;
  vehicleTypes: Record<string, string>;
  previewTitle: string;
  previewHint: string;
  previewLoading: string;
  previewError: string;
  previewRefresh: string;
  previewNoData: string;
  previewRoleLabels: Record<string, string>;
  systemTitle: string;
  labels: {
    version: string;
    homeAssistant: string;
    user: string;
    language: string;
  };
  notAvailable: string;
  repoLink: string;
  footer: string;
  privacyNote: string;
}

const REPOSITORY_URL = "https://github.com/tourmetry/ha-tourmetry";
const DEFAULT_VERSION = "0.1.4";

const COPY: Record<Language, Copy> = {
  de: {
    menuLabel: "Menü öffnen",
    eyebrow: "Home Assistant Integration · Meilenstein 1",
    heroTitle: "Deine Fahrten. Klar auf der Karte.",
    heroLead:
      "TourMetry macht aus deinem Fahrtenverlauf in InfluxDB ein verständliches Fahrtenbuch: Strecke, Dauer, Distanz und Verbrauch – direkt in Home Assistant.",
    statusPill: "Datenanbindung aktiv",
    statusPillError: "Datenvorschau nicht verfügbar",
    builtTitle: "Was schon steht",
    builtItems: [
      "Integration und Sidebar-Panel in Home Assistant",
      "InfluxDB 1.x lesend angebunden, inklusive Schema-Erkennung",
      "Fahrzeugprofile mit Entitätenzuordnung und Datenvorschau",
      "HACS, Branding und automatische Prüfungen",
    ],
    nextTitle: "Wie es weitergeht",
    milestones: [
      {
        id: "M2",
        title: "Fahrten erkennen",
        text: "Etappen, Stopps und Kennzahlen wie Distanz und Verbrauch berechnen.",
      },
      {
        id: "M3",
        title: "Karte & Matching",
        text: "Strecken auf einer OSM-Karte zeigen und optional auf Straßen matchen.",
      },
      {
        id: "M4",
        title: "Feinschliff & Beta",
        text: "Dokumentation, Qualitätsprüfung und öffentliche Beta-Vorbereitung.",
      },
    ],
    vehiclesTitle: "Fahrzeuge",
    vehiclesEmpty:
      "Noch kein Fahrzeug konfiguriert. Füge es unter Einstellungen → Geräte & Dienste → TourMetry hinzu.",
    mappedEntities: (count) =>
      count === 1 ? "1 Entität zugeordnet" : `${count} Entitäten zugeordnet`,
    vehicleTypes: {
      ev: "Elektroauto",
      ice: "Verbrenner",
      phev: "Plug-in-Hybrid",
    },
    previewTitle: "Datenvorschau",
    previewHint:
      "Live aus InfluxDB – die neuesten Messpunkte der zugeordneten Entitäten.",
    previewLoading: "Datenvorschau wird geladen …",
    previewError:
      "Datenvorschau konnte nicht geladen werden. Prüfe die InfluxDB-Verbindung.",
    previewRefresh: "Aktualisieren",
    previewNoData: "Noch keine Messpunkte in den letzten 30 Tagen.",
    previewRoleLabels: {
      tracker: "Standort",
      odometer: "Kilometerstand",
      battery_level: "Akkustand",
      fuel_level: "Tankfüllung",
    },
    systemTitle: "System",
    labels: {
      version: "TourMetry",
      homeAssistant: "Home Assistant",
      user: "Benutzer",
      language: "Sprache",
    },
    notAvailable: "–",
    repoLink: "Projekt auf GitHub",
    footer: "M1 · Datenanbindung · Mit Sorgfalt für Home Assistant gebaut",
    privacyNote: "Keine Telemetrie. Deine Standortdaten bleiben in deiner Installation.",
  },
  en: {
    menuLabel: "Open menu",
    eyebrow: "Home Assistant integration · Milestone 1",
    heroTitle: "Your trips. Clear on the map.",
    heroLead:
      "TourMetry turns your vehicle history in InfluxDB into a readable trip log: route, duration, distance and consumption — right inside Home Assistant.",
    statusPill: "Data connection active",
    statusPillError: "Data preview unavailable",
    builtTitle: "Already in place",
    builtItems: [
      "Integration and sidebar panel in Home Assistant",
      "Read-only InfluxDB 1.x connection with schema discovery",
      "Vehicle profiles with entity mapping and data preview",
      "HACS, branding and automated checks",
    ],
    nextTitle: "What comes next",
    milestones: [
      {
        id: "M2",
        title: "Detect trips",
        text: "Calculate legs, stops and metrics such as distance and consumption.",
      },
      {
        id: "M3",
        title: "Map & matching",
        text: "Show routes on an OSM map and optionally match them to roads.",
      },
      {
        id: "M4",
        title: "Polish & beta",
        text: "Documentation, quality review and public beta preparation.",
      },
    ],
    vehiclesTitle: "Vehicles",
    vehiclesEmpty:
      "No vehicle configured yet. Add one under Settings → Devices & services → TourMetry.",
    mappedEntities: (count) =>
      count === 1 ? "1 entity mapped" : `${count} entities mapped`,
    vehicleTypes: {
      ev: "Electric vehicle",
      ice: "Combustion vehicle",
      phev: "Plug-in hybrid",
    },
    previewTitle: "Data preview",
    previewHint:
      "Live from InfluxDB – the latest samples of the mapped entities.",
    previewLoading: "Loading data preview …",
    previewError:
      "Could not load the data preview. Check the InfluxDB connection.",
    previewRefresh: "Refresh",
    previewNoData: "No samples in the last 30 days yet.",
    previewRoleLabels: {
      tracker: "Location",
      odometer: "Odometer",
      battery_level: "Battery level",
      fuel_level: "Fuel level",
    },
    systemTitle: "System",
    labels: {
      version: "TourMetry",
      homeAssistant: "Home Assistant",
      user: "User",
      language: "Language",
    },
    notAvailable: "–",
    repoLink: "Project on GitHub",
    footer: "M1 · data connection · built with care for Home Assistant",
    privacyNote: "No telemetry. Your location data stays in your installation.",
  },
};

const brandMark = svg`
  <svg class="brand-mark" viewBox="0 0 40 40" aria-hidden="true">
    <defs>
      <linearGradient id="tm-brand-gradient" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#0f9f8f"></stop>
        <stop offset="1" stop-color="#2f6fed"></stop>
      </linearGradient>
    </defs>
    <rect x="1" y="1" width="38" height="38" rx="12" fill="url(#tm-brand-gradient)"></rect>
    <path
      d="M11 27.5 C15 27.5 14.5 13 20.5 13 C26 13 24.5 25.5 29.5 25.5"
      fill="none"
      stroke="white"
      stroke-width="2.4"
      stroke-linecap="round"
      stroke-dasharray="1 5.2"
    ></path>
    <circle cx="11" cy="27.5" r="3" fill="white"></circle>
    <circle cx="29.5" cy="25.5" r="3" fill="white" fill-opacity="0.9"></circle>
  </svg>
`;

const menuIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M4 7h16M4 12h16M4 17h16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
  </svg>
`;

const checkIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"></path>
  </svg>
`;

const routeIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="6" cy="18" r="2.2" fill="none" stroke="currentColor" stroke-width="2"></circle>
    <circle cx="18" cy="6" r="2.2" fill="none" stroke="currentColor" stroke-width="2"></circle>
    <path d="M8.2 18H13a3 3 0 0 0 0-6h-2a3 3 0 0 1 0-6h4.6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"></path>
  </svg>
`;

const pulseIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M3 12h4l2.2-6 4.2 12 2.4-6H21" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
  </svg>
`;

const carIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M4 15.5V12l2-5h12l2 5v3.5a1 1 0 0 1-1 1h-1.2a1.8 1.8 0 0 1-3.6 0H9.8a1.8 1.8 0 0 1-3.6 0H5a1 1 0 0 1-1-1Z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"></path>
    <path d="M6.3 12h11.4" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"></path>
  </svg>
`;

export class TourmetryPanel extends LitElement {
  static properties = {
    hass: { attribute: false },
    narrow: { type: Boolean },
    panel: { attribute: false },
    vehicles: { state: true },
    _preview: { state: true },
    _previewLoading: { state: true },
    _previewError: { state: true },
    _selectedVehicleId: { state: true },
  };

  declare hass?: TourmetryHass;
  declare narrow?: boolean;
  declare panel?: TourmetryPanelInfo;
  declare vehicles?: VehicleSummary[];
  declare _preview?: VehiclePreviewResponse;
  declare _previewLoading?: boolean;
  declare _previewError?: boolean;
  declare _selectedVehicleId?: string;

  private _vehiclesRequested = false;

  static styles = css`
    :host {
      --tm-teal: #0f9f8f;
      --tm-blue: #2f6fed;
      --tm-teal-soft: rgba(15, 159, 143, 0.13);
      --tm-blue-soft: rgba(47, 111, 237, 0.12);
      --tm-border: var(--divider-color, rgba(100, 116, 139, 0.22));
      --tm-muted: var(--secondary-text-color, #5b6773);
      display: block;
      min-height: 100vh;
      color: var(--primary-text-color, #1f2933);
      background:
        radial-gradient(1100px 520px at 88% -8%, rgba(47, 111, 237, 0.1), transparent 62%),
        radial-gradient(900px 480px at -6% 8%, rgba(15, 159, 143, 0.12), transparent 58%),
        var(--primary-background-color, #f3f6f8);
      font-family: var(
        --paper-font-body1_-_font-family,
        "Segoe UI",
        Roboto,
        "Helvetica Neue",
        Arial,
        sans-serif
      );
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }

    *,
    *::before,
    *::after {
      box-sizing: border-box;
    }

    .page {
      width: min(1120px, 100%);
      margin: 0 auto;
      padding: 20px clamp(18px, 4vw, 40px) 32px;
    }

    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }

    .topbar-start {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }

    .brand {
      display: inline-flex;
      align-items: center;
      gap: 11px;
      color: inherit;
      text-decoration: none;
      border-radius: 12px;
    }

    .brand-mark {
      display: block;
      width: 38px;
      height: 38px;
      flex: none;
      filter: drop-shadow(0 6px 12px rgba(47, 111, 237, 0.2));
    }

    .wordmark {
      font-size: 1.14rem;
      font-weight: 600;
      letter-spacing: -0.02em;
      white-space: nowrap;
    }

    .wordmark strong {
      font-weight: 800;
      background: linear-gradient(100deg, var(--tm-teal), var(--tm-blue));
      -webkit-background-clip: text;
      background-clip: text;
      color: transparent;
    }

    .stage-pill {
      flex: none;
      padding: 5px 11px;
      border: 1px solid var(--tm-border);
      border-radius: 999px;
      color: var(--tm-muted);
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.11em;
    }

    .icon-button {
      display: grid;
      place-items: center;
      width: 40px;
      height: 40px;
      padding: 0;
      border: 0;
      border-radius: 12px;
      color: inherit;
      background: transparent;
      cursor: pointer;
      flex: none;
    }

    .icon-button:hover {
      background: rgba(127, 127, 127, 0.12);
    }

    .icon-button svg {
      width: 24px;
      height: 24px;
    }

    .hero {
      padding: clamp(30px, 5vw, 58px) 0 clamp(26px, 3.5vw, 38px);
    }

    .eyebrow {
      margin: 0 0 14px;
      color: var(--tm-teal);
      font-size: 0.76rem;
      font-weight: 750;
      letter-spacing: 0.13em;
      text-transform: uppercase;
    }

    h1 {
      max-width: 850px;
      margin: 0;
      font-size: clamp(2.25rem, 5.4vw, 4rem);
      font-weight: 800;
      line-height: 1.03;
      letter-spacing: -0.038em;
    }

    .lead {
      max-width: 720px;
      margin: 18px 0 0;
      color: var(--tm-muted);
      font-size: clamp(1rem, 1.6vw, 1.16rem);
    }

    .pill-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 24px;
    }

    .status-pill,
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      min-height: 32px;
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 650;
    }

    .status-pill {
      color: var(--primary-text-color, #1f2933);
      background: var(--tm-teal-soft);
      border: 1px solid rgba(15, 159, 143, 0.22);
    }

    .status-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--tm-teal);
      box-shadow: 0 0 0 4px rgba(15, 159, 143, 0.14);
    }

    .status-pill.error {
      background: rgba(179, 38, 30, 0.1);
      border-color: rgba(179, 38, 30, 0.25);
    }

    .status-pill.error .status-dot {
      background: var(--error-color, #b3261e);
      box-shadow: 0 0 0 4px rgba(179, 38, 30, 0.14);
    }

    .chip {
      color: var(--tm-muted);
      border: 1px solid var(--tm-border);
      background: color-mix(in srgb, var(--card-background-color, #ffffff) 55%, transparent);
    }

    .grid {
      display: grid;
      grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
      gap: 18px;
    }

    .card {
      padding: clamp(20px, 2.6vw, 28px);
      border: 1px solid var(--tm-border);
      border-radius: 20px;
      background: var(--card-background-color, #ffffff);
      box-shadow: var(--ha-card-box-shadow, 0 14px 36px rgba(15, 23, 42, 0.055));
    }

    .wide-card {
      grid-column: 1 / -1;
    }

    .card-heading {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .card-heading h2 {
      margin: 0;
      font-size: 1.02rem;
      font-weight: 750;
      letter-spacing: -0.01em;
    }

    .card-icon {
      display: grid;
      place-items: center;
      width: 34px;
      height: 34px;
      flex: none;
      border-radius: 11px;
      background: var(--tm-teal-soft);
      color: var(--tm-teal);
    }

    .card-icon.next-icon {
      background: var(--tm-blue-soft);
      color: var(--tm-blue);
    }

    .card-icon.system-icon {
      background: rgba(127, 127, 127, 0.12);
      color: var(--tm-muted);
    }

    .card-icon.vehicle-icon {
      background: var(--tm-teal-soft);
      color: var(--tm-teal);
    }

    .card-icon svg {
      width: 18px;
      height: 18px;
    }

    .check-list {
      display: grid;
      gap: 12px;
      margin: 20px 0 0;
      padding: 0;
      list-style: none;
    }

    .check-list li {
      display: flex;
      align-items: flex-start;
      gap: 10px;
      font-size: 0.96rem;
    }

    .check {
      display: grid;
      place-items: center;
      width: 21px;
      height: 21px;
      flex: none;
      margin-top: 1px;
      border-radius: 50%;
      background: var(--tm-teal-soft);
      color: var(--tm-teal);
    }

    .check svg {
      width: 13px;
      height: 13px;
    }

    .milestones {
      display: grid;
      gap: 16px;
      margin: 20px 0 0;
      padding: 0;
      list-style: none;
    }

    .milestones li {
      display: grid;
      grid-template-columns: auto minmax(0, 1fr);
      gap: 12px;
    }

    .milestone-id {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 34px;
      height: 26px;
      margin-top: 1px;
      padding: 0 8px;
      border: 1px solid rgba(47, 111, 237, 0.2);
      border-radius: 999px;
      background: var(--tm-blue-soft);
      color: var(--tm-blue);
      font-size: 0.72rem;
      font-weight: 800;
      letter-spacing: 0.05em;
    }

    .milestones h3 {
      margin: 0 0 2px;
      font-size: 0.96rem;
      font-weight: 700;
    }

    .milestones p {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.9rem;
    }

    .vehicle-list {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 12px;
      margin-top: 20px;
    }

    .vehicle-item {
      padding: 14px 16px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
    }

    .vehicle-head {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }

    .vehicle-name {
      font-size: 0.98rem;
      font-weight: 750;
      overflow-wrap: anywhere;
    }

    .vehicle-tag {
      display: inline-flex;
      align-items: center;
      min-height: 24px;
      padding: 2px 9px;
      border: 1px solid rgba(15, 159, 143, 0.24);
      border-radius: 999px;
      background: var(--tm-teal-soft);
      color: var(--primary-text-color, #1f2933);
      font-size: 0.72rem;
      font-weight: 700;
    }

    .vehicle-meta,
    .empty-state {
      margin: 8px 0 0;
      color: var(--tm-muted);
      font-size: 0.88rem;
    }

    .empty-state {
      margin-top: 18px;
    }

    .vehicle-item.selected {
      border-color: var(--tm-teal);
      box-shadow: 0 0 0 1px var(--tm-teal);
    }

    .vehicle-preview-button,
    .ghost-button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 32px;
      padding: 4px 12px;
      border: 1px solid var(--tm-border);
      border-radius: 999px;
      background: transparent;
      color: var(--tm-teal);
      font: inherit;
      font-size: 0.78rem;
      font-weight: 700;
      cursor: pointer;
    }

    .vehicle-preview-button {
      margin-top: 12px;
    }

    .vehicle-preview-button:hover,
    .ghost-button:hover {
      background: var(--tm-teal-soft);
    }

    .preview-panel {
      margin-top: 20px;
      padding-top: 18px;
      border-top: 1px solid var(--tm-border);
    }

    .preview-head {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px 16px;
    }

    .preview-head h3 {
      margin: 0;
      font-size: 0.96rem;
      font-weight: 750;
    }

    .preview-head p {
      margin: 4px 0 0;
      color: var(--tm-muted);
      font-size: 0.84rem;
    }

    .preview-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
      margin-top: 14px;
    }

    .preview-role {
      padding: 13px 15px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
    }

    .preview-role-head {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 4px 10px;
    }

    .preview-role-name {
      font-size: 0.88rem;
      font-weight: 750;
    }

    .preview-measurement {
      color: var(--tm-muted);
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.74rem;
      overflow-wrap: anywhere;
    }

    .sample-list {
      display: grid;
      gap: 6px;
      margin: 10px 0 0;
      padding: 0;
      list-style: none;
    }

    .sample-list li {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 4px 10px;
      font-size: 0.8rem;
    }

    .sample-time {
      color: var(--tm-muted);
      font-variant-numeric: tabular-nums;
    }

    .sample-value {
      font-weight: 650;
      font-variant-numeric: tabular-nums;
      overflow-wrap: anywhere;
    }

    .preview-status,
    .preview-role-empty,
    .preview-role-error {
      margin: 8px 0 0;
      color: var(--tm-muted);
      font-size: 0.84rem;
    }

    .preview-panel > .preview-status {
      margin: 0;
    }

    .preview-panel > .ghost-button {
      margin-top: 10px;
    }

    .preview-error,
    .preview-role-error {
      color: var(--error-color, #b3261e);
    }

    .system-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin: 20px 0 0;
    }

    .system-grid dt {
      color: var(--tm-muted);
      font-size: 0.69rem;
      font-weight: 700;
      letter-spacing: 0.09em;
      text-transform: uppercase;
    }

    .system-grid dd {
      margin: 4px 0 0;
      overflow-wrap: anywhere;
      font-size: 0.95rem;
      font-weight: 650;
      font-variant-numeric: tabular-nums;
    }

    .footer {
      display: grid;
      gap: 8px;
      margin-top: 32px;
      padding-top: 18px;
      border-top: 1px solid var(--tm-border);
      color: var(--tm-muted);
      font-size: 0.8rem;
    }

    .footer p {
      margin: 0;
    }

    .footer-meta {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 8px 20px;
    }

    .footer-meta a {
      color: var(--tm-teal);
      font-weight: 700;
      text-decoration: none;
    }

    .footer-meta a:hover {
      text-decoration: underline;
    }

    :focus-visible {
      outline: 2px solid var(--tm-blue);
      outline-offset: 3px;
    }

    @media (max-width: 780px) {
      .grid {
        grid-template-columns: minmax(0, 1fr);
      }

      .wide-card {
        grid-column: auto;
      }

      .system-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
    }

    @media (max-width: 480px) {
      .page {
        padding-top: 14px;
      }

      .card {
        border-radius: 16px;
      }

      .footer-meta {
        display: grid;
      }
    }

    @media (prefers-reduced-motion: reduce) {
      * {
        scroll-behavior: auto !important;
      }
    }
  `;

  private readonly _handleMenuClick = (): void => {
    this.dispatchEvent(
      new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }),
    );
  };

  private get language(): Language {
    const language = this.hass?.locale?.language ?? this.hass?.language ?? "en";
    return language.toLowerCase().startsWith("de") ? "de" : "en";
  }

  private get copy(): Copy {
    return COPY[this.language];
  }

  protected updated(changedProperties: PropertyValues): void {
    super.updated(changedProperties);
    if (
      changedProperties.has("hass") &&
      this.hass !== undefined &&
      !this._vehiclesRequested
    ) {
      this._vehiclesRequested = true;
      void this._loadVehicles();
    }
  }

  private async _loadVehicles(): Promise<void> {
    const callApi = this.hass?.callApi;
    if (typeof callApi !== "function") {
      this.vehicles = [];
      return;
    }

    try {
      const response = (await callApi.call(
        this.hass,
        "GET",
        "tourmetry/vehicles",
      )) as VehiclesResponse;
      this.vehicles = Array.isArray(response?.vehicles)
        ? response.vehicles
        : [];
    } catch {
      this.vehicles = [];
    }

    if (this.vehicles.length > 0) {
      await this._loadPreview(this.vehicles[0].id);
    }
  }

  private async _loadPreview(vehicleId: string): Promise<void> {
    this._selectedVehicleId = vehicleId;
    this._previewLoading = true;
    this._previewError = false;

    const callApi = this.hass?.callApi;
    if (typeof callApi !== "function") {
      this._preview = undefined;
      this._previewLoading = false;
      return;
    }

    try {
      const response = (await callApi.call(
        this.hass,
        "GET",
        `tourmetry/vehicles/${encodeURIComponent(vehicleId)}/preview`,
      )) as VehiclePreviewResponse;
      this._preview = response;
      this._previewError = Boolean(response?.error);
    } catch {
      this._preview = undefined;
      this._previewError = true;
    } finally {
      this._previewLoading = false;
    }
  }

  private _formatTimestamp(timestamp: string): string {
    const date = new Date(timestamp);
    if (Number.isNaN(date.getTime())) {
      return timestamp;
    }
    const locale = this.language === "de" ? "de-DE" : "en-GB";
    return date.toLocaleString(locale, {
      day: "2-digit",
      month: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  private _formatSample(role: PreviewRole, sample: PreviewSample): string {
    if (role.role === "tracker") {
      const latitude = sample.values.latitude;
      const longitude = sample.values.longitude;
      if (typeof latitude === "number" && typeof longitude === "number") {
        return `${latitude.toFixed(5)}, ${longitude.toFixed(5)}`;
      }
      return this.copy.notAvailable;
    }

    const value = sample.values.value;
    if (typeof value !== "number") {
      return value === null || value === undefined
        ? this.copy.notAvailable
        : String(value);
    }
    const locale = this.language === "de" ? "de-DE" : "en-GB";
    const formatted = new Intl.NumberFormat(locale, {
      maximumFractionDigits: 2,
    }).format(value);
    return role.unit ? `${formatted} ${role.unit}` : formatted;
  }

  private _renderPreview() {
    const copy = this.copy;

    if (this._previewLoading) {
      return html`
        <div class="preview-panel">
          <p class="preview-status">${copy.previewLoading}</p>
        </div>
      `;
    }

    if (this._previewError) {
      return html`
        <div class="preview-panel">
          <p class="preview-status preview-error">${copy.previewError}</p>
          ${this._selectedVehicleId
            ? html`
                <button
                  class="ghost-button"
                  type="button"
                  @click=${() =>
                    void this._loadPreview(this._selectedVehicleId ?? "")}
                >
                  ${copy.previewRefresh}
                </button>
              `
            : nothing}
        </div>
      `;
    }

    const roles = this._preview?.roles ?? [];
    if (!this._preview || roles.length === 0) {
      return nothing;
    }

    return html`
      <div class="preview-panel">
        <div class="preview-head">
          <div>
            <h3>${copy.previewTitle}</h3>
            <p>${copy.previewHint}</p>
          </div>
          <button
            class="ghost-button"
            type="button"
            @click=${() =>
              this._selectedVehicleId &&
              void this._loadPreview(this._selectedVehicleId)}
          >
            ${copy.previewRefresh}
          </button>
        </div>
        <div class="preview-grid">
          ${roles.map((role) => {
            const label = copy.previewRoleLabels[role.role] ?? role.role;
            const samples = role.samples ?? [];
            return html`
              <div class="preview-role">
                <div class="preview-role-head">
                  <span class="preview-role-name">${label}</span>
                  <span class="preview-measurement"
                    >${role.measurement ?? ""}</span
                  >
                </div>
                ${role.error
                  ? html`<p class="preview-role-error">${role.error}</p>`
                  : samples.length === 0
                    ? html`<p class="preview-role-empty">${copy.previewNoData}</p>`
                    : html`
                        <ul class="sample-list">
                          ${samples.map(
                            (sample) => html`
                              <li>
                                <span class="sample-time"
                                  >${this._formatTimestamp(sample.timestamp)}</span
                                >
                                <span class="sample-value"
                                  >${this._formatSample(role, sample)}</span
                                >
                              </li>
                            `,
                          )}
                        </ul>
                      `}
              </div>
            `;
          })}
        </div>
      </div>
    `;
  }

  private _renderVehicles() {
    const copy = this.copy;
    const vehicles = this.vehicles ?? [];

    if (vehicles.length === 0) {
      return html`<p class="empty-state">${copy.vehiclesEmpty}</p>`;
    }

    return html`
      <div class="vehicle-list">
        ${vehicles.map((vehicle) => {
          const typeLabel =
            copy.vehicleTypes[vehicle.vehicle_type ?? ""] ??
            vehicle.vehicle_type ??
            "";
          const capacities: string[] = [];
          if (
            typeof vehicle.usable_battery_kwh === "number" &&
            vehicle.usable_battery_kwh > 0
          ) {
            capacities.push(`${vehicle.usable_battery_kwh} kWh`);
          }
          if (
            typeof vehicle.tank_capacity_l === "number" &&
            vehicle.tank_capacity_l > 0
          ) {
            capacities.push(`${vehicle.tank_capacity_l} l`);
          }
          const roleCount = Object.keys(vehicle.roles ?? {}).length;

          const selected = this._selectedVehicleId === vehicle.id;

          return html`
            <div class="vehicle-item ${selected ? "selected" : ""}">
              <div class="vehicle-head">
                <span class="vehicle-name">${vehicle.name}</span>
                ${typeLabel
                  ? html`<span class="vehicle-tag">${typeLabel}</span>`
                  : nothing}
              </div>
              <p class="vehicle-meta">
                ${copy.mappedEntities(roleCount)}${capacities.length > 0
                  ? ` · ${capacities.join(" · ")}`
                  : ""}
              </p>
              <button
                class="vehicle-preview-button"
                type="button"
                aria-pressed=${selected ? "true" : "false"}
                @click=${() => void this._loadPreview(vehicle.id)}
              >
                ${copy.previewTitle}
              </button>
            </div>
          `;
        })}
      </div>
      ${this._renderPreview()}
    `;
  }

  protected render() {
    const copy = this.copy;
    const version = this.panel?.config?.version ?? DEFAULT_VERSION;
    const repositoryUrl = this.panel?.config?.repository ?? REPOSITORY_URL;
    const hassVersion = this.hass?.config?.version ?? copy.notAvailable;
    const userName = this.hass?.user?.name ?? copy.notAvailable;

    return html`
      <div class="page">
        <header class="topbar">
          <div class="topbar-start">
            ${this.narrow === true
              ? html`
                  <button
                    class="icon-button"
                    type="button"
                    aria-label=${copy.menuLabel}
                    title=${copy.menuLabel}
                    @click=${this._handleMenuClick}
                  >
                    ${menuIcon}
                  </button>
                `
              : nothing}
            <a
              class="brand"
              href=${repositoryUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              ${brandMark}
              <span class="wordmark">Tour<strong>Metry</strong></span>
            </a>
          </div>
          <span class="stage-pill">M1</span>
        </header>

        <main>
          <section class="hero">
            <p class="eyebrow">${copy.eyebrow}</p>
            <h1>${copy.heroTitle}</h1>
            <p class="lead">${copy.heroLead}</p>
            <div class="pill-row">
              <span class="status-pill ${this._previewError ? "error" : ""}">
                <span class="status-dot" aria-hidden="true"></span>
                ${this._previewError ? copy.statusPillError : copy.statusPill}
              </span>
              <span class="chip">Home Assistant</span>
              <span class="chip">M1 · ${version}</span>
            </div>
          </section>

          <section class="grid">
            <article class="card">
              <div class="card-heading">
                <span class="card-icon" aria-hidden="true">${checkIcon}</span>
                <h2>${copy.builtTitle}</h2>
              </div>
              <ul class="check-list">
                ${copy.builtItems.map(
                  (item) => html`
                    <li>
                      <span class="check" aria-hidden="true">${checkIcon}</span>
                      <span>${item}</span>
                    </li>
                  `,
                )}
              </ul>
            </article>

            <article class="card">
              <div class="card-heading">
                <span class="card-icon next-icon" aria-hidden="true">
                  ${routeIcon}
                </span>
                <h2>${copy.nextTitle}</h2>
              </div>
              <ol class="milestones">
                ${copy.milestones.map(
                  (milestone) => html`
                    <li>
                      <span class="milestone-id">${milestone.id}</span>
                      <div>
                        <h3>${milestone.title}</h3>
                        <p>${milestone.text}</p>
                      </div>
                    </li>
                  `,
                )}
              </ol>
            </article>

            <article class="card wide-card">
              <div class="card-heading">
                <span class="card-icon vehicle-icon" aria-hidden="true">
                  ${carIcon}
                </span>
                <h2>${copy.vehiclesTitle}</h2>
              </div>
              ${this._renderVehicles()}
            </article>

            <article class="card wide-card">
              <div class="card-heading">
                <span class="card-icon system-icon" aria-hidden="true">
                  ${pulseIcon}
                </span>
                <h2>${copy.systemTitle}</h2>
              </div>
              <dl class="system-grid">
                <div>
                  <dt>${copy.labels.version}</dt>
                  <dd>${version}</dd>
                </div>
                <div>
                  <dt>${copy.labels.homeAssistant}</dt>
                  <dd>${hassVersion}</dd>
                </div>
                <div>
                  <dt>${copy.labels.user}</dt>
                  <dd>${userName}</dd>
                </div>
                <div>
                  <dt>${copy.labels.language}</dt>
                  <dd>${this.language.toUpperCase()}</dd>
                </div>
              </dl>
            </article>
          </section>
        </main>

        <footer class="footer">
          <p>${copy.footer}</p>
          <div class="footer-meta">
            <span>${copy.privacyNote}</span>
            <a
              href=${repositoryUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              ${copy.repoLink}
            </a>
          </div>
        </footer>
      </div>
    `;
  }
}

if (!customElements.get("tourmetry-panel")) {
  customElements.define("tourmetry-panel", TourmetryPanel);
}
