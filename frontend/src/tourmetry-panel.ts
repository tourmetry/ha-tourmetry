import { LitElement, css, html, nothing, svg } from "lit";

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
  builtTitle: string;
  builtItems: string[];
  nextTitle: string;
  milestones: Milestone[];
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
const DEFAULT_VERSION = "0.0.1";

const COPY: Record<Language, Copy> = {
  de: {
    menuLabel: "Menü öffnen",
    eyebrow: "Home Assistant Integration · Meilenstein 0",
    heroTitle: "Deine Fahrten. Klar auf der Karte.",
    heroLead:
      "TourMetry macht aus deinem Fahrtenverlauf in InfluxDB ein verständliches Fahrtenbuch: Strecke, Dauer, Distanz und Verbrauch – direkt in Home Assistant.",
    statusPill: "Grundgerüst aktiv",
    builtTitle: "Was schon steht",
    builtItems: [
      "Integration und Sidebar-Panel in Home Assistant",
      "HACS-Grundgerüst und MIT-Lizenz",
      "Automatische Prüfungen für Code, Panel und Integration",
      "Vorbereitet für Deutsch, Englisch und mehrere Fahrzeuge",
    ],
    nextTitle: "Wie es weitergeht",
    milestones: [
      {
        id: "M1",
        title: "Daten anbinden",
        text: "InfluxDB 1.x lesend verbinden, Fahrzeug anlegen und Entitäten zuordnen.",
      },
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
    ],
    systemTitle: "System",
    labels: {
      version: "TourMetry",
      homeAssistant: "Home Assistant",
      user: "Benutzer",
      language: "Sprache",
    },
    notAvailable: "–",
    repoLink: "Projekt auf GitHub",
    footer: "M0 · Grundgerüst · Mit Sorgfalt für Home Assistant gebaut",
    privacyNote: "Keine Telemetrie. Deine Standortdaten bleiben in deiner Installation.",
  },
  en: {
    menuLabel: "Open menu",
    eyebrow: "Home Assistant integration · Milestone 0",
    heroTitle: "Your trips. Clear on the map.",
    heroLead:
      "TourMetry turns your vehicle history in InfluxDB into a readable trip log: route, duration, distance and consumption — right inside Home Assistant.",
    statusPill: "Foundation active",
    builtTitle: "Already in place",
    builtItems: [
      "Integration and sidebar panel in Home Assistant",
      "HACS foundation and MIT license",
      "Automated checks for code, panel and integration",
      "Ready for English, German and multiple vehicles",
    ],
    nextTitle: "What comes next",
    milestones: [
      {
        id: "M1",
        title: "Connect data",
        text: "Connect InfluxDB 1.x read-only, create a vehicle and map entities.",
      },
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
    ],
    systemTitle: "System",
    labels: {
      version: "TourMetry",
      homeAssistant: "Home Assistant",
      user: "User",
      language: "Language",
    },
    notAvailable: "–",
    repoLink: "Project on GitHub",
    footer: "M0 · foundation · built with care for Home Assistant",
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

export class TourmetryPanel extends LitElement {
  static properties = {
    hass: { attribute: false },
    narrow: { type: Boolean },
    panel: { attribute: false },
  };

  declare hass?: TourmetryHass;
  declare narrow?: boolean;
  declare panel?: TourmetryPanelInfo;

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

    .system-card {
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

      .system-card {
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
          <span class="stage-pill">M0</span>
        </header>

        <main>
          <section class="hero">
            <p class="eyebrow">${copy.eyebrow}</p>
            <h1>${copy.heroTitle}</h1>
            <p class="lead">${copy.heroLead}</p>
            <div class="pill-row">
              <span class="status-pill">
                <span class="status-dot" aria-hidden="true"></span>
                ${copy.statusPill}
              </span>
              <span class="chip">Home Assistant</span>
              <span class="chip">M0 · ${version}</span>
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

            <article class="card system-card">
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
