import {
  LitElement,
  css,
  html,
  nothing,
  svg,
  unsafeCSS,
  type PropertyValues,
} from "lit";
import {
  TourmetryTripMap,
  maplibreCss,
  type TripMapData,
  type TripMapIcon,
  type TripMapMarkerData,
  type TripMapRouteLine,
} from "./trip-map";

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
  config?: {
    version?: string;
    unit_system?: { length?: string; volume?: string };
  };
  callApi?: <T>(
    method: string,
    path: string,
    parameters?: unknown,
  ) => Promise<T>;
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

interface JourneyStop {
  id?: string | null;
  start: string;
  end: string;
  duration_s: number;
  kind?: string;
  latitude?: number;
  longitude?: number;
  start_point?: [number, number];
  end_point?: [number, number];
  electric_gain_pct?: number | null;
  electric_gain_kwh?: number | null;
  fuel_gain_pct?: number | null;
  fuel_gain_l?: number | null;
  charging_power_kw?: number | null;
}

interface LegMatching {
  status?: string;
  provider?: string;
  source?: string;
  matched_at?: string | null;
  distance_m?: number | null;
  used_for_distance?: boolean;
  geometry?: [number, number][];
}

interface JourneyMatching {
  status?: string;
  enabled?: boolean;
  configured?: boolean;
  provider?: string;
  trigger?: string;
  legs_total?: number;
  legs_matched?: number;
  needs_match?: boolean;
  all_matched?: boolean;
}

interface JourneyLeg {
  id: string;
  start: string;
  end: string;
  duration_s: number;
  distance_m?: number | null;
  distance_source?: string | null;
  raw_distance_m?: number;
  electric_energy_kwh?: number | null;
  electric_consumption_kwh_100km?: number | null;
  electric_estimated?: boolean;
  fuel_consumed_l?: number | null;
  fuel_consumption_l_100km?: number | null;
  fuel_estimated?: boolean;
  quality?: string[];
  stops?: JourneyStop[];
  track?: [string, number, number][];
  start_point?: [number, number];
  end_point?: [number, number];
  matching?: LegMatching;
}

interface Journey {
  id: string;
  vehicle_id: string;
  vehicle_name?: string;
  vehicle_type?: string;
  start: string;
  end: string;
  total_duration_s: number;
  driving_duration_s: number;
  distance_m?: number | null;
  distance_source?: string | null;
  raw_distance_m?: number;
  electric_energy_kwh?: number | null;
  electric_consumption_kwh_100km?: number | null;
  electric_estimated?: boolean;
  fuel_consumed_l?: number | null;
  fuel_consumption_l_100km?: number | null;
  fuel_estimated?: boolean;
  quality?: string[];
  merged?: boolean;
  matching?: JourneyMatching;
  stops?: JourneyStop[];
  legs?: JourneyLeg[];
  previous_journey_id?: string | null;
  next_journey_id?: string | null;
  previous_stop?: JourneyStop | null;
}

interface JourneysResponse {
  journeys?: Journey[];
  vehicle_id?: string;
  total?: number;
  limit?: number;
  offset?: number;
  has_more?: boolean;
  last_sync?: string | null;
  error?: string;
}

interface JourneyDetailResponse extends Journey {
  error?: string;
}

interface MergeResponse {
  journey?: Journey;
  error?: string;
}

interface SplitResponse {
  journeys?: Journey[];
  error?: string;
}

interface SyncResponse {
  status?: string;
  last_sync?: string | null;
  error?: string;
}

interface MapSettings {
  style?: string;
  style_url?: string;
  attribution?: string;
  provider?: string;
  preset?: boolean;
}

interface MatchingSettings {
  enabled?: boolean;
  configured?: boolean;
  provider?: string;
  trigger?: string;
}

interface SettingsResponse {
  map?: MapSettings;
  matching?: MatchingSettings;
  error?: string;
}

interface MatchLegResult {
  leg_id?: string;
  status?: string;
  error?: string | null;
  details?: Record<string, unknown> | null;
}

interface MatchResponse {
  journey?: JourneyDetailResponse;
  result?: {
    status?: string;
    legs?: MatchLegResult[];
  };
  error?: string;
}

interface MapSplitPreview {
  legId: string;
  timestamp: string;
  latitude: number;
  longitude: number;
  distanceM: number;
}

type MapSplitHint = "too_far" | "too_close";

interface JourneyFilters {
  from?: string;
  to?: string;
  minDistanceM?: number;
  maxDistanceM?: number;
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
  vehicleOpen: string;
  tripsTitle: string;
  tripsHint: string;
  tripsLoading: string;
  tripsSyncing: string;
  tripsError: string;
  tripsSyncError: string;
  tripsEmpty: string;
  tripsSync: string;
  tripsRefresh: string;
  tripsLastSync: (value: string) => string;
  tripsNeverSynced: string;
  tripsLoadMore: string;
  tripsLoadingMore: string;
  tripsCount: (loaded: number, total: number) => string;
  tripsNoMatches: string;
  filterFrom: string;
  filterTo: string;
  filterLengthFrom: (unit: string) => string;
  filterLengthTo: (unit: string) => string;
  filterApply: string;
  filterReset: string;
  filterErrors: Record<string, string>;
  mapLabel: string;
  mapStart: string;
  mapEnd: string;
  mapLoading: string;
  mapEmpty: string;
  mapFallback: string;
  mapLegendMatched: string;
  mapLegendGps: string;
  mapExpand: string;
  mapCollapse: string;
  vehicleSelectorLabel: string;
  tripMapBadge: string;
  tripDistance: string;
  tripConsumption: string;
  tripLegs: (count: number) => string;
  tripTotalDuration: string;
  tripDrivingDuration: string;
  tripElectricConsumption: string;
  tripFuelConsumption: string;
  tripTimeline: string;
  tripMergedBadge: string;
  tripQuality: string;
  tripLegLabel: (index: number) => string;
  tripStopLabel: string;
  tripSourceOdometer: string;
  tripSourceMatched: string;
  tripSourceGps: string;
  tripSourceMixed: string;
  matchingTitle: string;
  matchingStatusMatched: (provider: string) => string;
  matchingStatusPartial: (matched: number, total: number) => string;
  matchingStatusGps: string;
  matchingStatusStale: string;
  matchingStatusRunning: string;
  matchingButton: string;
  matchingRematchButton: string;
  rawTrackShow: string;
  rawTrackHide: string;
  matchingErrors: Record<string, string>;
  matchingErrorGeneric: string;
  matchingLegErrorPrefix: (index: number) => string;
  matchingImplausibleGeometryTooShort: string;
  matchingImplausibleInvalidCoordinate: string;
  matchingImplausibleInvalidDistance: string;
  matchingImplausibleGeometryMismatch: (
    geometry: string,
    matched: string,
  ) => string;
  matchingImplausibleRawMismatch: (matched: string, raw: string) => string;
  matchingImplausibleDiscontinuousPaths: (gap: string) => string;
  matchingImplausibleChunkSeam: (gap: string) => string;
  matchingImplausibleEndpointStart: (drift: string, tolerance: string) => string;
  matchingImplausibleEndpointEnd: (drift: string, tolerance: string) => string;
  matchingImplausibleEndpointBoth: (
    start: string,
    end: string,
    tolerance: string,
  ) => string;
  matchingImplausibleUnknown: string;
  tripEstimated: string;
  tripMergePrevious: string;
  tripMergeNext: string;
  tripSplit: string;
  tripStopCharging: string;
  tripStopRefueling: string;
  tripStopBoth: string;
  tripApprox: string;
  tripSplitAtStop: string;
  tripSplitLegTitle: string;
  tripSplitStopOptions: string;
  tripSplitByPoint: string;
  tripSplitPointPlaceholder: string;
  tripSplitAtPoint: string;
  tripSplitOnMap: string;
  splitMapTitle: string;
  splitMapHint: string;
  splitMapPreview: (time: string) => string;
  splitMapConfirm: string;
  splitMapCancel: string;
  splitMapMarkerTitle: string;
  splitMapTooFar: string;
  splitMapTooClose: string;
  tripActionError: string;
  tripActionRunning: string;
  tripQualityLabels: Record<string, string>;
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
const DEFAULT_VERSION = "0.7.0";
const JOURNEY_PAGE_SIZE = 20;
const JOURNEY_MAX_PAGE_SIZE = 200;
const STOP_NOTABLE_MIN_DURATION_S = 240;
const DEFAULT_MAP_SETTINGS: MapSettings = {
  style: "openfreemap_liberty",
  style_url: "https://tiles.openfreemap.org/styles/liberty",
  attribution: "OpenFreeMap · © OpenMapTiles · Data from OpenStreetMap",
  provider: "openfreemap",
  preset: true,
};
const DEFAULT_MATCHING_SETTINGS: MatchingSettings = {
  enabled: false,
  configured: false,
  provider: "valhalla",
  trigger: "manual",
};
const ROUTE_COLORS = ["#0f9f8f", "#2f6fed", "#d97706", "#7c3aed", "#db2777", "#0891b2"];
const SPLIT_MAP_MAX_DISTANCE_M = 300;
const SPLIT_MAP_EDGE_MARGIN_MS = 2000;

const COPY: Record<Language, Copy> = {
  de: {
    menuLabel: "Menü öffnen",
    eyebrow: "Home Assistant Integration · Meilenstein 3",
    heroTitle: "Deine Fahrten. Klar auf der Karte.",
    heroLead:
      "TourMetry macht aus deinem Fahrtenverlauf in InfluxDB ein verständliches Fahrtenbuch: Strecke, Dauer, Distanz und Verbrauch – direkt in Home Assistant.",
    statusPill: "Fahrtenanalyse & Karte aktiv",
    statusPillError: "Fahrten momentan nicht verfügbar",
    builtTitle: "Was schon steht",
    builtItems: [
      "Integration und Sidebar-Panel in Home Assistant",
      "InfluxDB 1.x lesend angebunden, inklusive Schema-Erkennung",
      "Fahrzeugprofile mit Entitätenzuordnung und Datenvorschau",
      "Fahrten automatisch erkannt – mit Etappen, Stopps, Distanz und Verbrauch",
      "Lade- und Tankstopps anhand der Füllstände erkannt und beziffert",
      "Fahrten zusammenführen, auftrennen und Etappen manuell teilen",
      "Karte mit MapLibre, OpenFreeMap-Presets und Routenanzeige",
    ],
    nextTitle: "Wie es weitergeht",
    milestones: [
      {
        id: "M3",
        title: "Map Matching & interaktive Karte",
        text: "Routen optional auf Straßen einrasten und die Karte interaktiv zum Teilen nutzen.",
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
    vehicleOpen: "Fahrten anzeigen",
    tripsTitle: "Fahrten",
    tripsHint:
      "Aus InfluxDB erkannt – Fahrt antippen für Kennzahlen, Etappen und Stopps.",
    tripsLoading: "Fahrten werden geladen …",
    tripsSyncing: "Fahrten werden aus InfluxDB synchronisiert …",
    tripsError: "Fahrten konnten nicht geladen werden.",
    tripsSyncError:
      "Synchronisierung fehlgeschlagen. Prüfe die InfluxDB-Verbindung.",
    tripsEmpty:
      "Noch keine Fahrten gefunden. Synchronisiere erneut oder prüfe die zugeordneten Entitäten.",
    tripsSync: "Jetzt synchronisieren",
    tripsRefresh: "Aktualisieren",
    tripsLastSync: (value) => `Zuletzt synchronisiert: ${value}`,
    tripsNeverSynced: "Noch nicht synchronisiert",
    tripsLoadMore: "Weitere Fahrten laden",
    tripsLoadingMore: "Weitere Fahrten werden geladen …",
    tripsCount: (loaded, total) => `${loaded} von ${total} Fahrten`,
    tripsNoMatches: "Keine Fahrten für die aktuellen Filter.",
    filterFrom: "Datum von",
    filterTo: "Datum bis",
    filterLengthFrom: (unit) => `Länge von (${unit})`,
    filterLengthTo: (unit) => `Länge bis (${unit})`,
    filterApply: "Anwenden",
    filterReset: "Zurücksetzen",
    filterErrors: {
      invalid_date_range:
        "„Datum von“ darf nicht nach „Datum bis“ liegen.",
      invalid_length: "Gib für die Länge eine gültige nicht-negative Zahl ein.",
      invalid_length_range:
        "„Länge von“ darf nicht größer als „Länge bis“ sein.",
    },
    mapLabel: "Karte der ausgewählten Fahrt",
    mapStart: "Start",
    mapEnd: "Ziel",
    mapLoading: "Route wird geladen …",
    mapEmpty: "Noch keine Fahrt zum Anzeigen.",
    mapFallback:
      "Kartenhintergrund nicht verfügbar – Route wird ohne Kacheln angezeigt.",
    mapLegendMatched: "Gematchte Route",
    mapLegendGps: "GPS-Track (Rohdaten)",
    mapExpand: "Karte im Vollbild öffnen",
    mapCollapse: "Vollbild schließen",
    vehicleSelectorLabel: "Fahrzeug auswählen",
    tripMapBadge: "Karte",
    tripDistance: "Distanz",
    tripConsumption: "Verbrauch",
    tripLegs: (count) => (count === 1 ? "1 Etappe" : `${count} Etappen`),
    tripTotalDuration: "Gesamtdauer",
    tripDrivingDuration: "Fahrzeit",
    tripElectricConsumption: "Stromverbrauch",
    tripFuelConsumption: "Kraftstoffverbrauch",
    tripTimeline: "Etappen & Stopps",
    tripMergedBadge: "Zusammengeführt",
    tripQuality: "Hinweise",
    tripLegLabel: (index) => `Etappe ${index}`,
    tripStopLabel: "Stopp",
    tripSourceOdometer: "Kilometerstand",
    tripSourceMatched: "Map Matching",
    tripSourceGps: "GPS-Track",
    tripSourceMixed: "Gemischt",
    matchingTitle: "Map Matching",
    matchingStatusMatched: (provider) => `Route: gematcht (${provider})`,
    matchingStatusPartial: (matched, total) =>
      `Route: ${matched} von ${total} Etappen gematcht`,
    matchingStatusGps: "Route: Rohdaten (GPS)",
    matchingStatusStale: "Route: Match veraltet",
    matchingStatusRunning: "Route wird gematcht …",
    matchingButton: "Route matchen",
    matchingRematchButton: "Route neu matchen",
    rawTrackShow: "Rohdaten anzeigen",
    rawTrackHide: "Rohdaten ausblenden",
    matchingErrors: {
      auth_failed:
        "Authentifizierung am Matching-Dienst fehlgeschlagen. Prüfe Benutzername und Passwort.",
      connection_failed:
        "Matching-Dienst nicht erreichbar. Prüfe URL, Netzwerk und Reverse Proxy.",
      timeout: "Matching-Dienst hat nicht rechtzeitig geantwortet.",
      rate_limited:
        "Matching-Dienst hat das Rate-Limit erreicht. Versuche es später erneut.",
      invalid_response:
        "Matching-Dienst hat eine ungültige Antwort geliefert.",
      implausible_result:
        "Das Matching-Ergebnis war unplausibel und wurde verworfen. Die Rohroute bleibt sichtbar.",
      provider_error:
        "Matching-Dienst konnte die Route nicht verarbeiten. Die Rohroute bleibt sichtbar.",
      insufficient_track:
        "Der Track hat zu wenige gültige Punkte für ein Matching.",
      invalid_track: "Der Track konnte nicht verarbeitet werden.",
      track_changed:
        "Der Track hat sich während des Matchings geändert. Bitte erneut matchen.",
      matching_disabled: "Map Matching ist deaktiviert.",
      matching_not_configured:
        "Map Matching ist nicht vollständig konfiguriert. Prüfe die Integrationsoptionen.",
      matching_in_progress:
        "Für diese Fahrt läuft bereits ein Matching. Bitte kurz warten.",
    },
    matchingErrorGeneric:
      "Route konnte nicht gematcht werden. Die Rohroute bleibt sichtbar.",
    matchingLegErrorPrefix: (index) => `Etappe ${index}: `,
    matchingImplausibleGeometryTooShort:
      "Die gematchte Geometrie hat zu wenige Punkte und wurde verworfen.",
    matchingImplausibleInvalidCoordinate:
      "Die gematchte Geometrie enthält ungültige Koordinaten und wurde verworfen.",
    matchingImplausibleInvalidDistance:
      "Die gematchte Distanz ist nicht positiv und wurde verworfen.",
    matchingImplausibleGeometryMismatch: (geometry, matched) =>
      `Geometrie (${geometry}) und gemeldete Distanz (${matched}) passen nicht zusammen.`,
    matchingImplausibleRawMismatch: (matched, raw) =>
      `Gematchte Distanz (${matched}) passt nicht zur Rohdistanz (${raw}).`,
    matchingImplausibleDiscontinuousPaths: (gap) =>
      `Die GPS-Punkte liegen teilweise zu weit auseinander (größte Lücke ${gap}). Erhöhe bei Valhalla meili.default.breakage_distance (z. B. auf 20000) oder verwende eine höhere Punktdichte.`,
    matchingImplausibleChunkSeam: (gap) =>
      `An der Übergangsstelle zwischen zwei Abschnitten weicht die gematchte Route um ${gap} ab und wurde verworfen.`,
    matchingImplausibleEndpointStart: (drift, tolerance) =>
      `Startpunkt weicht ${drift} vom Roh-Track ab (erlaubt ${tolerance}).`,
    matchingImplausibleEndpointEnd: (drift, tolerance) =>
      `Endpunkt weicht ${drift} vom Roh-Track ab (erlaubt ${tolerance}).`,
    matchingImplausibleEndpointBoth: (start, end, tolerance) =>
      `Start- und Endpunkt weichen vom Roh-Track ab (Start ${start}, Ende ${end}; erlaubt ${tolerance}).`,
    matchingImplausibleUnknown:
      "Das Matching-Ergebnis wurde als unplausibel verworfen. Die Rohroute bleibt sichtbar.",
    tripEstimated: "aus Füllstand × Kapazität",
    tripMergePrevious: "Mit vorheriger Fahrt verbinden",
    tripMergeNext: "Mit nächster Fahrt verbinden",
    tripSplit: "Auftrennen",
    tripStopCharging: "Ladestopp",
    tripStopRefueling: "Tankstopp",
    tripStopBoth: "Lade- & Tankstopp",
    tripApprox: "ca.",
    tripSplitAtStop: "Etappe hier trennen",
    tripSplitLegTitle: "Etappe trennen",
    tripSplitStopOptions: "Erkannte Stopps",
    tripSplitByPoint: "Oder an einem Track-Punkt:",
    tripSplitPointPlaceholder: "Punkt wählen …",
    tripSplitAtPoint: "An diesem Punkt trennen",
    tripSplitOnMap: "Auf der Karte teilen",
    splitMapTitle: "Etappe auf der Karte teilen",
    splitMapHint:
      "Auf die Route in der Karte klicken, um den Trennpunkt zu wählen.",
    splitMapPreview: (time) => `Trennpunkt: ${time}`,
    splitMapConfirm: "Etappe hier trennen",
    splitMapCancel: "Abbrechen",
    splitMapMarkerTitle: "Trennpunkt",
    splitMapTooFar:
      "Klick war zu weit von der Route entfernt. Bitte näher an die Route klicken.",
    splitMapTooClose:
      "Der Trennpunkt liegt zu nah am Anfang oder Ende der Etappe.",
    tripActionError: "Aktion konnte nicht ausgeführt werden.",
    tripActionRunning: "Wird aktualisiert …",
    tripQualityLabels: {
      gps_distance_fallback: "Distanz aus GPS-Track (ohne Kilometerstand)",
      odometer_missing: "Kein Kilometerstand im Zeitraum gefunden",
      odometer_invalid:
        "Kilometerstand nicht plausibel – GPS-Distanz verwendet",
      level_missing: "Füllstand im Zeitraum nicht gefunden",
      capacity_missing: "Kapazität fehlt – Verbrauch nicht berechenbar",
      energy_delta_invalid:
        "Kein positiver Füllstandsverlust – Verbrauch nicht berechenbar",
      unit_unsupported: "Einheit der Füllstandsentität wird nicht unterstützt",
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
    footer: "M3.2 · Karte, Routen & Matching · Mit Sorgfalt für Home Assistant gebaut",
    privacyNote: "Keine Telemetrie. Deine Standortdaten bleiben in deiner Installation.",
  },
  en: {
    menuLabel: "Open menu",
    eyebrow: "Home Assistant integration · Milestone 3",
    heroTitle: "Your trips. Clear on the map.",
    heroLead:
      "TourMetry turns your vehicle history in InfluxDB into a readable trip log: route, duration, distance and consumption — right inside Home Assistant.",
    statusPill: "Trip analysis & map active",
    statusPillError: "Trips temporarily unavailable",
    builtTitle: "Already in place",
    builtItems: [
      "Integration and sidebar panel in Home Assistant",
      "Read-only InfluxDB 1.x connection with schema discovery",
      "Vehicle profiles with entity mapping and data preview",
      "Automatically detected trips with legs, stops, distance and consumption",
      "Charging and refueling stops detected from level changes and quantified",
      "Merge trips, split them into legs and split individual legs manually",
      "MapLibre map with OpenFreeMap presets and route display",
    ],
    nextTitle: "What comes next",
    milestones: [
      {
        id: "M3",
        title: "Map matching & interactive map",
        text: "Optionally snap routes to roads and use the map interactively for splitting.",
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
    vehicleOpen: "Show trips",
    tripsTitle: "Trips",
    tripsHint:
      "Detected from InfluxDB – tap a trip for metrics, legs and stops.",
    tripsLoading: "Loading trips …",
    tripsSyncing: "Syncing trips from InfluxDB …",
    tripsError: "Could not load trips.",
    tripsSyncError: "Sync failed. Check the InfluxDB connection.",
    tripsEmpty:
      "No trips found yet. Sync again or check the mapped entities.",
    tripsSync: "Sync now",
    tripsRefresh: "Refresh",
    tripsLastSync: (value) => `Last synced: ${value}`,
    tripsNeverSynced: "Not synced yet",
    tripsLoadMore: "Load more trips",
    tripsLoadingMore: "Loading more trips …",
    tripsCount: (loaded, total) => `${loaded} of ${total} trips`,
    tripsNoMatches: "No trips match the current filters.",
    filterFrom: "Date from",
    filterTo: "Date to",
    filterLengthFrom: (unit) => `Length from (${unit})`,
    filterLengthTo: (unit) => `Length to (${unit})`,
    filterApply: "Apply",
    filterReset: "Reset",
    filterErrors: {
      invalid_date_range: "“Date from” must not be after “Date to”.",
      invalid_length: "Enter a valid non-negative number for the length.",
      invalid_length_range: "“Length from” must not exceed “Length to”.",
    },
    mapLabel: "Map of the selected trip",
    mapStart: "Start",
    mapEnd: "Destination",
    mapLoading: "Loading route …",
    mapEmpty: "No trip to display yet.",
    mapFallback: "Map background unavailable – showing route without tiles.",
    mapLegendMatched: "Matched route",
    mapLegendGps: "GPS track (raw)",
    mapExpand: "Open map in fullscreen",
    mapCollapse: "Close fullscreen",
    vehicleSelectorLabel: "Select vehicle",
    tripMapBadge: "Map",
    tripDistance: "Distance",
    tripConsumption: "Consumption",
    tripLegs: (count) => (count === 1 ? "1 leg" : `${count} legs`),
    tripTotalDuration: "Total duration",
    tripDrivingDuration: "Driving time",
    tripElectricConsumption: "Electric consumption",
    tripFuelConsumption: "Fuel consumption",
    tripTimeline: "Legs & stops",
    tripMergedBadge: "Merged",
    tripQuality: "Notes",
    tripLegLabel: (index) => `Leg ${index}`,
    tripStopLabel: "Stop",
    tripSourceOdometer: "Odometer",
    tripSourceMatched: "Map matching",
    tripSourceGps: "GPS track",
    tripSourceMixed: "Mixed",
    matchingTitle: "Map matching",
    matchingStatusMatched: (provider) => `Route: matched (${provider})`,
    matchingStatusPartial: (matched, total) =>
      `Route: ${matched} of ${total} legs matched`,
    matchingStatusGps: "Route: raw data (GPS)",
    matchingStatusStale: "Route: match outdated",
    matchingStatusRunning: "Matching route …",
    matchingButton: "Match route",
    matchingRematchButton: "Re-match route",
    rawTrackShow: "Show raw data",
    rawTrackHide: "Hide raw data",
    matchingErrors: {
      auth_failed:
        "Authentication with the matching service failed. Check username and password.",
      connection_failed:
        "Matching service unreachable. Check URL, network and reverse proxy.",
      timeout: "Matching service did not respond in time.",
      rate_limited:
        "Matching service rate limit reached. Try again later.",
      invalid_response:
        "Matching service returned an invalid response.",
      implausible_result:
        "The matching result was implausible and was discarded. The raw route stays visible.",
      provider_error:
        "Matching service could not process the route. The raw route stays visible.",
      insufficient_track:
        "The track has too few valid points for matching.",
      invalid_track: "The track could not be processed.",
      track_changed:
        "The track changed while matching. Please match again.",
      matching_disabled: "Map matching is disabled.",
      matching_not_configured:
        "Map matching is not fully configured. Check the integration options.",
      matching_in_progress:
        "A match is already running for this trip. Please wait a moment.",
    },
    matchingErrorGeneric:
      "Could not match the route. The raw route stays visible.",
    matchingLegErrorPrefix: (index) => `Leg ${index}: `,
    matchingImplausibleGeometryTooShort:
      "The matched geometry has too few points and was discarded.",
    matchingImplausibleInvalidCoordinate:
      "The matched geometry contains invalid coordinates and was discarded.",
    matchingImplausibleInvalidDistance:
      "The matched distance is not positive and was discarded.",
    matchingImplausibleGeometryMismatch: (geometry, matched) =>
      `Geometry (${geometry}) and reported distance (${matched}) do not fit together.`,
    matchingImplausibleRawMismatch: (matched, raw) =>
      `Matched distance (${matched}) does not fit the raw distance (${raw}).`,
    matchingImplausibleDiscontinuousPaths: (gap) =>
      `Some GPS points are too far apart (largest gap ${gap}). Increase Valhalla's meili.default.breakage_distance (for example to 20000) or use a higher track point density.`,
    matchingImplausibleChunkSeam: (gap) =>
      `At the boundary between two track sections the matched route deviates by ${gap} and was discarded.`,
    matchingImplausibleEndpointStart: (drift, tolerance) =>
      `Start point deviates ${drift} from the raw track (allowed ${tolerance}).`,
    matchingImplausibleEndpointEnd: (drift, tolerance) =>
      `End point deviates ${drift} from the raw track (allowed ${tolerance}).`,
    matchingImplausibleEndpointBoth: (start, end, tolerance) =>
      `Start and end point deviate from the raw track (start ${start}, end ${end}; allowed ${tolerance}).`,
    matchingImplausibleUnknown:
      "The matching result was implausible and was discarded. The raw route stays visible.",
    tripEstimated: "from level × capacity",
    tripMergePrevious: "Merge with previous trip",
    tripMergeNext: "Merge with next trip",
    tripSplit: "Split into legs",
    tripStopCharging: "Charging stop",
    tripStopRefueling: "Refueling stop",
    tripStopBoth: "Charging & refueling stop",
    tripApprox: "approx.",
    tripSplitAtStop: "Split leg here",
    tripSplitLegTitle: "Split leg",
    tripSplitStopOptions: "Detected stops",
    tripSplitByPoint: "Or at a track point:",
    tripSplitPointPlaceholder: "Choose point …",
    tripSplitAtPoint: "Split at this point",
    tripSplitOnMap: "Split on map",
    splitMapTitle: "Split leg on the map",
    splitMapHint: "Click the route on the map to choose the split point.",
    splitMapPreview: (time) => `Split point: ${time}`,
    splitMapConfirm: "Split leg here",
    splitMapCancel: "Cancel",
    splitMapMarkerTitle: "Split point",
    splitMapTooFar:
      "Click was too far from the route. Please click closer to the route.",
    splitMapTooClose: "The split point is too close to the start or end of the leg.",
    tripActionError: "Action failed.",
    tripActionRunning: "Updating …",
    tripQualityLabels: {
      gps_distance_fallback: "Distance from GPS track (no odometer)",
      odometer_missing: "No odometer reading found in range",
      odometer_invalid: "Odometer implausible – using GPS distance",
      level_missing: "Level reading missing in range",
      capacity_missing: "Capacity missing – consumption unavailable",
      energy_delta_invalid:
        "No positive level drop – consumption unavailable",
      unit_unsupported: "Mapped level entity unit is not supported",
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
    footer: "M3.2 · map, routes & matching · built with care for Home Assistant",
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

const expandIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"></path>
  </svg>
`;

const closeIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M6 6l12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"></path>
  </svg>
`;

const startMarkerIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="12" cy="12" r="7" fill="currentColor"></circle>
  </svg>
`;

const endMarkerIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="12" cy="12" r="6" fill="none" stroke="currentColor" stroke-width="3"></circle>
  </svg>
`;

const chargingMarkerIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M13 2 5 14h6l-1 8 8-12h-6l1-8Z" fill="currentColor"></path>
  </svg>
`;

const refuelingMarkerIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <path d="M12 2C8.5 7.5 5 11 5 15a7 7 0 0 0 14 0c0-4-3.5-7.5-7-13Z" fill="currentColor"></path>
  </svg>
`;

const stopMarkerIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="12" cy="12" r="5" fill="currentColor"></circle>
  </svg>
`;

const splitMarkerIcon = svg`
  <svg viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="12" cy="12" r="4.5" fill="none" stroke="currentColor" stroke-width="2.4"></circle>
    <path d="M12 2v5M12 17v5M2 12h5M17 12h5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"></path>
  </svg>
`;

export class TourmetryPanel extends LitElement {
  static properties = {
    hass: { attribute: false },
    narrow: { type: Boolean },
    panel: { attribute: false },
    vehicles: { state: true },
    _selectedVehicleId: { state: true },
    _journeys: { state: true },
    _journeysLoading: { state: true },
    _journeysLoadingMore: { state: true },
    _journeysError: { state: true },
    _filterFrom: { state: true },
    _filterTo: { state: true },
    _filterMin: { state: true },
    _filterMax: { state: true },
    _filterError: { state: true },
    _journeysTotal: { state: true },
    _journeysHasMore: { state: true },
    _lastSync: { state: true },
    _syncRunning: { state: true },
    _syncError: { state: true },
    _selectedJourneyId: { state: true },
    _journeyDetail: { state: true },
    _journeyDetailLoading: { state: true },
    _journeyDetailError: { state: true },
    _journeyActionRunning: { state: true },
    _journeyActionError: { state: true },
    _journeyMatchingRunning: { state: true },
    _journeyMatchingErrors: { state: true },
    _splitPointLegId: { state: true },
    _splitPointValue: { state: true },
    _mapSettings: { state: true },
    _matchingSettings: { state: true },
    _mapJourney: { state: true },
    _mapLoading: { state: true },
    _mapFallback: { state: true },
    _mapExpanded: { state: true },
    _showRawTrack: { state: true },
    _splitModeLegId: { state: true },
    _splitPreview: { state: true },
    _splitHint: { state: true },
  };

  declare hass?: TourmetryHass;
  declare narrow?: boolean;
  declare panel?: TourmetryPanelInfo;
  declare vehicles?: VehicleSummary[];
  declare _selectedVehicleId?: string;
  declare _journeys?: Journey[];
  declare _journeysLoading?: boolean;
  declare _journeysLoadingMore?: boolean;
  declare _journeysError?: boolean;
  declare _filterFrom?: string;
  declare _filterTo?: string;
  declare _filterMin?: string;
  declare _filterMax?: string;
  declare _filterError?: string;
  declare _journeysTotal?: number;
  declare _journeysHasMore?: boolean;
  declare _lastSync?: string | null;
  declare _syncRunning?: boolean;
  declare _syncError?: boolean;
  declare _selectedJourneyId?: string;
  declare _journeyDetail?: JourneyDetailResponse;
  declare _journeyDetailLoading?: boolean;
  declare _journeyDetailError?: boolean;
  declare _journeyActionRunning?: boolean;
  declare _journeyActionError?: boolean;
  declare _journeyMatchingRunning?: boolean;
  declare _journeyMatchingErrors?: string[];
  declare _splitPointLegId?: string;
  declare _splitPointValue?: string;
  declare _mapSettings?: MapSettings;
  declare _matchingSettings?: MatchingSettings;
  declare _mapJourney?: JourneyDetailResponse;
  declare _mapLoading?: boolean;
  declare _mapFallback?: boolean;
  declare _mapExpanded?: boolean;
  declare _showRawTrack?: boolean;
  declare _splitModeLegId?: string;
  declare _splitPreview?: MapSplitPreview;
  declare _splitHint?: MapSplitHint;

  private _vehiclesRequested = false;
  private _mapSettingsRequested = false;
  private _hasRendered = false;
  private _journeysRequestId = 0;
  private _mapRequestId = 0;
  private _tripMap?: TourmetryTripMap;
  private _tripMapContainer?: HTMLElement;
  private _appliedMapJourney?: JourneyDetailResponse;
  private _appliedMapStateKey?: string;
  private _appliedJourneyFilters: JourneyFilters = {};
  private readonly _autoSyncAttempted = new Set<string>();
  private readonly _autoMatchAttempted = new Set<string>();

  private _matchingReady(): boolean {
    return (
      this._matchingSettings?.enabled === true &&
      this._matchingSettings?.configured === true
    );
  }

  private _toggleRawTrack(): void {
    this._showRawTrack = this._showRawTrack !== true;
  }

  private _cancelMapSplit(): void {
    this._splitModeLegId = undefined;
    this._splitPreview = undefined;
    this._splitHint = undefined;
  }

  private _startMapSplit(legId: string): void {
    if (
      this._journeyActionRunning === true ||
      this._journeyMatchingRunning === true ||
      this._syncRunning === true
    ) {
      return;
    }
    const detail = this._journeyDetail;
    if (!detail?.legs?.some((leg) => leg.id === legId)) {
      return;
    }
    this._splitModeLegId = legId;
    this._splitPreview = undefined;
    this._splitHint = undefined;
  }

  private _haversineMeters(
    lat1: number,
    lon1: number,
    lat2: number,
    lon2: number,
  ): number {
    const toRad = (value: number): number => (value * Math.PI) / 180;
    const deltaLat = toRad(lat2 - lat1);
    const deltaLon = toRad(lon2 - lon1);
    const a =
      Math.sin(deltaLat / 2) ** 2 +
      Math.cos(toRad(lat1)) *
        Math.cos(toRad(lat2)) *
        Math.sin(deltaLon / 2) ** 2;
    return (
      2 *
      6371000 *
      Math.asin(Math.min(1, Math.sqrt(a)))
    );
  }

  private _nearestTrackSplit(
    leg: JourneyLeg,
    lng: number,
    lat: number,
  ): MapSplitPreview | null {
    const points: { ms: number; lat: number; lon: number }[] = [];
    for (const point of leg.track ?? []) {
      if (!Array.isArray(point) || point.length < 3) {
        continue;
      }
      const ms = Date.parse(point[0]);
      const pointLat = Number(point[1]);
      const pointLon = Number(point[2]);
      if (
        !Number.isFinite(ms) ||
        !Number.isFinite(pointLat) ||
        !Number.isFinite(pointLon)
      ) {
        continue;
      }
      points.push({ ms, lat: pointLat, lon: pointLon });
    }
    if (points.length < 2) {
      return null;
    }

    const cosLat = Math.cos((lat * Math.PI) / 180);
    const clickX = lng * cosLat;
    const clickY = lat;
    let best: MapSplitPreview | null = null;
    for (let index = 1; index < points.length; index += 1) {
      const first = points[index - 1];
      const second = points[index];
      const x1 = first.lon * cosLat;
      const y1 = first.lat;
      const x2 = second.lon * cosLat;
      const y2 = second.lat;
      const dx = x2 - x1;
      const dy = y2 - y1;
      const denominator = dx * dx + dy * dy;
      let fraction =
        denominator > 0
          ? ((clickX - x1) * dx + (clickY - y1) * dy) / denominator
          : 0;
      fraction = Math.max(0, Math.min(1, fraction));
      const pointLat = first.lat + (second.lat - first.lat) * fraction;
      const pointLon = first.lon + (second.lon - first.lon) * fraction;
      const distanceM = this._haversineMeters(
        lat,
        lng,
        pointLat,
        pointLon,
      );
      if (best === null || distanceM < best.distanceM) {
        const ms = first.ms + (second.ms - first.ms) * fraction;
        best = {
          legId: leg.id,
          timestamp: new Date(ms).toISOString(),
          latitude: pointLat,
          longitude: pointLon,
          distanceM,
        };
      }
    }
    return best;
  }

  private _handleMapClick(position: { lng: number; lat: number }): void {
    const legId = this._splitModeLegId;
    const journey = this._journeyDetail;
    if (
      !legId ||
      !journey ||
      journey.id !== this._selectedJourneyId ||
      this._journeyActionRunning === true ||
      this._journeyMatchingRunning === true ||
      this._syncRunning === true
    ) {
      return;
    }
    const leg = journey.legs?.find((item) => item.id === legId);
    if (!leg) {
      return;
    }
    const candidate = this._nearestTrackSplit(leg, position.lng, position.lat);
    if (
      candidate === null ||
      candidate.distanceM > SPLIT_MAP_MAX_DISTANCE_M
    ) {
      this._splitPreview = undefined;
      this._splitHint = "too_far";
      return;
    }
    const startMs = Date.parse(leg.start);
    const endMs = Date.parse(leg.end);
    const timestampMs = Date.parse(candidate.timestamp);
    if (
      Number.isFinite(startMs) &&
      Number.isFinite(endMs) &&
      Number.isFinite(timestampMs) &&
      (timestampMs <= startMs + SPLIT_MAP_EDGE_MARGIN_MS ||
        timestampMs >= endMs - SPLIT_MAP_EDGE_MARGIN_MS)
    ) {
      this._splitPreview = undefined;
      this._splitHint = "too_close";
      return;
    }
    this._splitHint = undefined;
    this._splitPreview = candidate;
    this._splitModeLegId = legId;
  }

  private _splitHintText(hint?: MapSplitHint): string {
    if (hint === "too_close") {
      return this.copy.splitMapTooClose;
    }
    return this.copy.splitMapTooFar;
  }

  private _providerLabel(provider?: string): string {
    if (provider === "valhalla") {
      return "Valhalla";
    }
    if (provider === "osrm") {
      return "OSRM";
    }
    return provider ?? "";
  }

  private _matchErrorText(code?: string | null): string {
    if (!code) {
      return this.copy.matchingErrorGeneric;
    }
    return this.copy.matchingErrors[code] ?? this.copy.matchingErrorGeneric;
  }

  private _asNumber(value: unknown): number | null {
    return typeof value === "number" && Number.isFinite(value) ? value : null;
  }

  private _distanceDetail(value: unknown): string | null {
    const number = this._asNumber(value);
    return number === null ? null : this._formatDistance(number);
  }

  private _implausibleDetailText(details: Record<string, unknown>): string {
    const copy = this.copy;
    const check = typeof details.check === "string" ? details.check : "";
    if (check === "geometry_too_short") {
      return copy.matchingImplausibleGeometryTooShort;
    }
    if (check === "invalid_coordinate") {
      return copy.matchingImplausibleInvalidCoordinate;
    }
    if (check === "invalid_distance") {
      return copy.matchingImplausibleInvalidDistance;
    }
    if (check === "geometry_distance_mismatch") {
      const geometry = this._distanceDetail(details.geometry_distance_m);
      const matched = this._distanceDetail(details.matched_distance_m);
      if (geometry !== null && matched !== null) {
        return copy.matchingImplausibleGeometryMismatch(geometry, matched);
      }
    }
    if (check === "raw_distance_mismatch") {
      const matched = this._distanceDetail(details.matched_distance_m);
      const raw = this._distanceDetail(details.raw_distance_m);
      if (matched !== null && raw !== null) {
        return copy.matchingImplausibleRawMismatch(matched, raw);
      }
    }
    if (check === "discontinuous_paths") {
      const gap = this._distanceDetail(details.max_point_gap_m);
      if (gap !== null) {
        return copy.matchingImplausibleDiscontinuousPaths(gap);
      }
    }
    if (check === "chunk_seam_gap") {
      const gap = this._distanceDetail(details.seam_gap_m);
      if (gap !== null) {
        return copy.matchingImplausibleChunkSeam(gap);
      }
    }
    if (check === "endpoint_drift") {
      const start = this._asNumber(details.start_drift_m);
      const end = this._asNumber(details.end_drift_m);
      const tolerance = this._asNumber(details.tolerance_m);
      if (start !== null && end !== null && tolerance !== null) {
        const startText = this._formatDistance(start);
        const endText = this._formatDistance(end);
        const toleranceText = this._formatDistance(tolerance);
        const startOff = start > tolerance;
        const endOff = end > tolerance;
        if (startOff && endOff) {
          return copy.matchingImplausibleEndpointBoth(
            startText,
            endText,
            toleranceText,
          );
        }
        if (endOff) {
          return copy.matchingImplausibleEndpointEnd(endText, toleranceText);
        }
        return copy.matchingImplausibleEndpointStart(startText, toleranceText);
      }
    }
    return copy.matchingImplausibleUnknown;
  }

  private _matchLegErrorText(leg: MatchLegResult, index: number): string {
    const code = leg.error ?? "generic";
    const prefix = this.copy.matchingLegErrorPrefix(index + 1);
    if (code === "implausible_result") {
      const details =
        leg.details && typeof leg.details === "object" ? leg.details : {};
      return `${prefix}${this._implausibleDetailText(details)}`;
    }
    return `${prefix}${this._matchErrorText(code)}`;
  }

  private readonly _handleKeydown = (event: KeyboardEvent): void => {
    if (event.key === "Escape" && this._splitModeLegId !== undefined) {
      this._cancelMapSplit();
      return;
    }
    if (event.key === "Escape" && this._mapExpanded === true) {
      void this._exitMapFullscreen();
    }
  };

  private readonly _handleFullscreenChange = (): void => {
    if (this._mapExpanded === true && !this._isNativeFullscreen()) {
      this._mapExpanded = false;
    }
  };

  static styles = [
    css`
    :host {
      --tm-teal: #0f9f8f;
      --tm-blue: #2f6fed;
      --tm-teal-soft: rgba(15, 159, 143, 0.13);
      --tm-blue-soft: rgba(47, 111, 237, 0.12);
      --tm-border: var(--divider-color, rgba(100, 116, 139, 0.22));
      --tm-muted: var(--secondary-text-color, #5b6773);
      --tm-trips-height: clamp(520px, 68vh, 760px);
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
      width: min(1480px, 100%);
      margin: 0 auto;
      padding: 20px clamp(18px, 3vw, 40px) 32px;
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
      padding: clamp(20px, 3.2vw, 38px) 0 clamp(18px, 2.4vw, 28px);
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

    .ghost-button:disabled {
      opacity: 0.55;
      cursor: default;
    }

    .trips-panel {
      margin-top: 20px;
    }

    .trips-head {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px 16px;
    }

    .trips-head p {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.88rem;
    }

    .trip-filters {
      margin-top: 12px;
      padding: 10px 12px;
      border: 1px solid var(--tm-border);
      border-radius: 12px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
    }

    .filter-row {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-end;
      gap: 8px 10px;
    }

    .filter-field {
      display: grid;
      gap: 3px;
      min-width: 104px;
      color: var(--tm-muted);
      font-size: 0.7rem;
      font-weight: 700;
    }

    .filter-input {
      min-height: 32px;
      padding: 4px 8px;
      border: 1px solid var(--tm-border);
      border-radius: 10px;
      background: var(--card-background-color, #ffffff);
      color: var(--primary-text-color, #1f2933);
      font: inherit;
      font-size: 0.8rem;
    }

    .filter-input-number {
      width: 112px;
    }

    .filter-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-left: auto;
    }

    .filter-error {
      margin: 8px 0 0;
      color: var(--error-color, #b3261e);
      font-size: 0.8rem;
    }

    .trips-status {
      margin: 10px 0 0;
      color: var(--tm-muted);
      font-size: 0.86rem;
    }

    .trips-error {
      color: var(--error-color, #b3261e);
    }

    .trips-empty {
      display: grid;
      gap: 10px;
      justify-items: flex-start;
      margin-top: 16px;
    }

    .trips-empty p {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.9rem;
    }

    .journey-groups {
      display: grid;
      gap: 18px;
      margin-top: 16px;
    }

    .day-group {
      display: grid;
      gap: 8px;
    }

    .day-heading {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.72rem;
      font-weight: 750;
      letter-spacing: 0.09em;
      text-transform: uppercase;
    }

    .journey-list {
      display: grid;
      gap: 8px;
    }

    .journey-entry {
      display: grid;
      gap: 8px;
    }

    .journey-item {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px 18px;
      width: 100%;
      padding: 12px 14px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
      color: inherit;
      font: inherit;
      text-align: left;
      cursor: pointer;
    }

    .journey-item:hover {
      border-color: color-mix(in srgb, var(--tm-teal) 55%, var(--tm-border));
      background: var(--tm-teal-soft);
    }

    .journey-item.active {
      border-color: color-mix(in srgb, var(--tm-teal) 55%, var(--tm-border));
      background: color-mix(in srgb, var(--tm-teal-soft) 55%, transparent);
    }

    .journey-item.selected {
      border-color: var(--tm-teal);
      box-shadow: 0 0 0 1px var(--tm-teal);
    }

    .journey-badge.map-badge {
      background: var(--tm-teal-soft);
      color: var(--tm-teal);
    }

    .journey-main {
      display: grid;
      gap: 2px;
      min-width: 150px;
    }

    .journey-time {
      font-size: 0.95rem;
      font-weight: 750;
      font-variant-numeric: tabular-nums;
    }

    .journey-meta {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      color: var(--tm-muted);
      font-size: 0.8rem;
    }

    .journey-badge {
      display: inline-flex;
      align-items: center;
      min-height: 22px;
      padding: 1px 8px;
      border-radius: 999px;
      background: var(--tm-blue-soft);
      color: var(--tm-blue);
      font-size: 0.7rem;
      font-weight: 700;
    }

    .journey-metrics {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: flex-end;
      gap: 6px 16px;
    }

    .journey-metric {
      display: grid;
      gap: 1px;
      min-width: 74px;
    }

    .journey-metric-label {
      color: var(--tm-muted);
      font-size: 0.68rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }

    .journey-metric-value {
      font-size: 0.9rem;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
    }

    .trip-detail {
      padding: 14px 16px 16px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 38%,
        transparent
      );
    }

    .trip-detail > .trips-status {
      margin: 0 0 10px;
    }

    .trip-detail-head {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px 16px;
    }

    .trip-detail-head h3 {
      margin: 0;
      font-size: 1rem;
      font-weight: 750;
    }

    .trip-detail-sub {
      margin: 4px 0 0;
      color: var(--tm-muted);
      font-size: 0.84rem;
    }

    .trip-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }

    .matching-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px 12px;
      margin-top: 12px;
      padding: 10px 12px;
      border: 1px solid var(--tm-border);
      border-radius: 12px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
    }

    .matching-info {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px 10px;
      min-width: 0;
    }

    .matching-title {
      font-size: 0.82rem;
      font-weight: 750;
    }

    .matching-status {
      color: var(--tm-muted);
      font-size: 0.8rem;
    }

    .matching-status.matched {
      color: var(--tm-teal);
      font-weight: 700;
    }

    .matching-actions {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }

    .matching-errors {
      margin: 8px 0 0;
      padding: 9px 12px 9px 28px;
      border: 1px solid rgba(179, 38, 30, 0.22);
      border-radius: 12px;
      background: rgba(179, 38, 30, 0.06);
      color: var(--error-color, #b3261e);
      font-size: 0.82rem;
    }

    .split-map-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px 12px;
      margin-top: 12px;
      padding: 10px 12px;
      border: 1px solid rgba(245, 158, 11, 0.45);
      border-radius: 12px;
      background: rgba(245, 158, 11, 0.09);
    }

    .split-map-info {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px 10px;
      min-width: 0;
    }

    .split-map-title {
      font-size: 0.82rem;
      font-weight: 750;
    }

    .split-map-status {
      color: var(--tm-muted);
      font-size: 0.8rem;
      font-variant-numeric: tabular-nums;
    }

    .split-map-error {
      flex-basis: 100%;
      margin: 0;
      color: var(--error-color, #b3261e);
      font-size: 0.8rem;
    }

    .metric-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      gap: 10px;
      margin-top: 14px;
    }

    .metric-tile {
      padding: 12px 14px;
      border: 1px solid var(--tm-border);
      border-radius: 14px;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 55%,
        transparent
      );
    }

    .metric-label {
      color: var(--tm-muted);
      font-size: 0.69rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .metric-value {
      margin-top: 3px;
      font-size: 1.02rem;
      font-weight: 750;
      font-variant-numeric: tabular-nums;
      overflow-wrap: anywhere;
    }

    .metric-sub {
      margin-top: 2px;
      color: var(--tm-muted);
      font-size: 0.78rem;
      overflow-wrap: anywhere;
    }

    .trip-quality {
      margin-top: 14px;
      padding: 10px 12px;
      border: 1px solid rgba(47, 111, 237, 0.16);
      border-radius: 12px;
      background: rgba(47, 111, 237, 0.08);
    }

    .trip-quality h4,
    .trip-timeline h4 {
      margin: 0;
      color: var(--tm-muted);
      font-size: 0.76rem;
      font-weight: 750;
      letter-spacing: 0.05em;
      text-transform: uppercase;
    }

    .trip-quality ul {
      margin: 6px 0 0;
      padding-left: 18px;
      color: var(--tm-muted);
      font-size: 0.83rem;
    }

    .trip-timeline {
      margin-top: 16px;
    }

    .timeline {
      display: grid;
      gap: 8px;
      margin-top: 8px;
    }

    .timeline-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 6px 14px;
      padding: 9px 12px;
      border: 1px solid var(--tm-border);
      border-radius: 12px;
      font-size: 0.84rem;
    }

    .timeline-row.stop-row {
      border-style: dashed;
      background: transparent;
      color: var(--tm-muted);
    }

    .timeline-main {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      min-width: 0;
    }

    .timeline-kind {
      display: inline-flex;
      align-items: center;
      min-height: 22px;
      padding: 1px 8px;
      border-radius: 999px;
      background: var(--tm-teal-soft);
      color: var(--primary-text-color, #1f2933);
      font-size: 0.69rem;
      font-weight: 750;
    }

    .timeline-row.stop-row .timeline-kind {
      background: rgba(127, 127, 127, 0.13);
    }

    .timeline-time {
      color: var(--tm-muted);
      font-variant-numeric: tabular-nums;
    }

    .timeline-values {
      display: flex;
      flex-wrap: wrap;
      gap: 4px 12px;
      font-weight: 650;
      font-variant-numeric: tabular-nums;
    }

    .timeline-row.stop-row .timeline-values {
      font-weight: 600;
    }

    .timeline-row.stop-row.charging .timeline-kind {
      background: rgba(15, 159, 143, 0.2);
      color: var(--tm-teal);
    }

    .timeline-row.stop-row.refueling .timeline-kind {
      background: var(--tm-blue-soft);
      color: var(--tm-blue);
    }

    .timeline-row.stop-row.charging_refueling .timeline-kind {
      background: linear-gradient(
        100deg,
        rgba(15, 159, 143, 0.2),
        rgba(47, 111, 237, 0.18)
      );
      color: var(--tm-blue);
    }

    .small-button {
      min-height: 26px;
      padding: 2px 10px;
      font-size: 0.72rem;
    }

    .leg-stops {
      display: grid;
      gap: 6px;
    }

    .leg-split {
      margin: 2px 0 6px 14px;
      color: var(--tm-muted);
      font-size: 0.8rem;
    }

    .leg-split summary {
      cursor: pointer;
      font-weight: 650;
    }

    .leg-split-section {
      margin-top: 10px;
    }

    .leg-split-label {
      display: block;
      margin-bottom: 6px;
      color: var(--tm-muted);
      font-size: 0.74rem;
      font-weight: 700;
    }

    .leg-split-controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }

    .split-point-select {
      max-width: 100%;
      min-height: 32px;
      padding: 4px 8px;
      border: 1px solid var(--tm-border);
      border-radius: 10px;
      background: var(--card-background-color, #ffffff);
      color: inherit;
      font: inherit;
      font-size: 0.8rem;
    }

    .trips-more {
      display: flex;
      justify-content: center;
      margin-top: 16px;
    }

    .day-stop-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 6px 14px;
      margin: -2px 0 2px 14px;
      padding: 7px 12px;
      border-left: 3px solid var(--tm-border);
      border-radius: 0 12px 12px 0;
      background: color-mix(
        in srgb,
        var(--primary-background-color, #f3f6f8) 48%,
        transparent
      );
      color: var(--tm-muted);
      font-size: 0.8rem;
    }

    .day-stop-row.charging {
      border-left-color: var(--tm-teal);
      background: color-mix(in srgb, var(--tm-teal-soft) 65%, transparent);
    }

    .day-stop-row.refueling {
      border-left-color: var(--tm-blue);
      background: color-mix(in srgb, var(--tm-blue-soft) 55%, transparent);
    }

    .day-stop-row.charging_refueling {
      border-left-color: var(--tm-blue);
      background: linear-gradient(
        90deg,
        color-mix(in srgb, var(--tm-teal-soft) 65%, transparent),
        color-mix(in srgb, var(--tm-blue-soft) 55%, transparent)
      );
    }

    .day-stop-main {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }

    .day-stop-kind {
      color: var(--primary-text-color, #1f2933);
      font-weight: 750;
    }

    .day-stop-values {
      display: flex;
      flex-wrap: wrap;
      gap: 4px 12px;
      font-variant-numeric: tabular-nums;
    }

    .trips-card-head {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px 20px;
    }

    .vehicle-switcher {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .vehicle-pill {
      display: inline-flex;
      align-items: baseline;
      gap: 8px;
      min-height: 34px;
      padding: 5px 12px;
      border: 1px solid var(--tm-border);
      border-radius: 999px;
      background: transparent;
      color: inherit;
      font: inherit;
      cursor: pointer;
    }

    .vehicle-pill:hover {
      background: var(--tm-teal-soft);
    }

    .vehicle-pill.active {
      border-color: var(--tm-teal);
      background: var(--tm-teal-soft);
      box-shadow: 0 0 0 1px var(--tm-teal);
    }

    .vehicle-pill-name {
      font-size: 0.86rem;
      font-weight: 700;
    }

    .vehicle-pill-type {
      color: var(--tm-muted);
      font-size: 0.72rem;
    }

    .trips-layout {
      display: grid;
      grid-template-columns: minmax(360px, 400px) minmax(0, 1fr);
      gap: 20px;
      align-items: start;
      margin-top: 18px;
    }

    .trips-list-column {
      min-width: 0;
      max-height: calc(var(--tm-trips-height) + 34px);
      overflow-y: auto;
      padding-right: 4px;
      overscroll-behavior: contain;
      scrollbar-width: thin;
    }

    .trips-list-column .trips-panel {
      margin-top: 0;
    }

    .trips-map-column {
      position: sticky;
      top: 16px;
      min-width: 0;
    }

    .map-wrap {
      display: grid;
      gap: 8px;
    }

    .map-frame {
      position: relative;
      height: var(--tm-trips-height);
      overflow: hidden;
      border: 1px solid var(--tm-border);
      border-radius: 16px;
      background: #e8eef1;
    }

    .map-frame.expanded,
    .map-frame:fullscreen {
      position: fixed;
      inset: 0;
      z-index: 1000;
      width: 100vw;
      height: 100vh;
      height: 100dvh;
      margin: 0;
      border: 0;
      border-radius: 0;
      background: #e8eef1;
      box-shadow: none;
    }

    .map-frame:fullscreen::backdrop {
      background: #0f172a;
    }

    .map-expand-button {
      position: absolute;
      top: 10px;
      left: 10px;
      z-index: 20;
      display: grid;
      place-items: center;
      width: 38px;
      height: 38px;
      padding: 0;
      border: 1px solid var(--tm-border);
      border-radius: 12px;
      background: color-mix(
        in srgb,
        var(--card-background-color, #ffffff) 94%,
        transparent
      );
      color: var(--primary-text-color, #1f2933);
      cursor: pointer;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.16);
    }

    .map-expand-button svg {
      display: block;
      width: 19px;
      height: 19px;
    }

    .map-expand-button:hover {
      background: var(--tm-teal-soft);
    }

    .map-frame.expanded .map-expand-button,
    .map-frame:fullscreen .map-expand-button {
      top: calc(env(safe-area-inset-top, 0px) + 14px);
      left: calc(env(safe-area-inset-left, 0px) + 14px);
      z-index: 20;
      width: 42px;
      height: 42px;
      border-color: color-mix(in srgb, var(--tm-border) 70%, #64748b);
      background: var(--card-background-color, #ffffff);
      box-shadow: 0 6px 20px rgba(15, 23, 42, 0.3);
    }

    .map-frame.expanded .maplibregl-ctrl-top-right,
    .map-frame:fullscreen .maplibregl-ctrl-top-right {
      padding-top: env(safe-area-inset-top, 0px);
      padding-right: env(safe-area-inset-right, 0px);
    }

    .map-frame.expanded .maplibregl-ctrl-bottom-right,
    .map-frame:fullscreen .maplibregl-ctrl-bottom-right {
      padding-right: env(safe-area-inset-right, 0px);
      padding-bottom: env(safe-area-inset-bottom, 0px);
    }

    .map-frame.expanded .map-chip,
    .map-frame:fullscreen .map-chip {
      top: calc(env(safe-area-inset-top, 0px) + 12px);
    }

    .map-frame.expanded .map-fallback-note,
    .map-frame:fullscreen .map-fallback-note {
      bottom: calc(env(safe-area-inset-bottom, 0px) + 36px);
    }

    .map-canvas {
      width: 100%;
      height: 100%;
      background: #e8eef1;
    }

    .map-overlay {
      position: absolute;
      inset: 0;
      z-index: 2;
      display: grid;
      place-items: center;
      padding: 24px;
      color: var(--tm-muted);
      font-size: 0.88rem;
      text-align: center;
      background: color-mix(
        in srgb,
        var(--card-background-color, #ffffff) 55%,
        transparent
      );
      pointer-events: none;
    }

    .map-chip {
      position: absolute;
      top: 12px;
      left: 50%;
      z-index: 3;
      padding: 4px 10px;
      transform: translateX(-50%);
      white-space: nowrap;
      border: 1px solid var(--tm-border);
      border-radius: 999px;
      background: var(--card-background-color, #ffffff);
      color: var(--tm-muted);
      font-size: 0.78rem;
      font-weight: 650;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.14);
    }

    .map-fallback-note {
      position: absolute;
      right: 12px;
      bottom: 36px;
      left: 12px;
      z-index: 3;
      padding: 6px 10px;
      border-radius: 10px;
      background: rgba(255, 255, 255, 0.94);
      color: #334155;
      font-size: 0.76rem;
      line-height: 1.35;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.15);
      pointer-events: none;
    }

    .map-legend {
      display: flex;
      flex-wrap: wrap;
      gap: 6px 14px;
      color: var(--tm-muted);
      font-size: 0.76rem;
    }

    .map-legend-item {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }

    .map-legend-line {
      width: 18px;
      height: 3px;
      border-radius: 2px;
      background: var(--tm-teal);
    }

    .map-legend-line.raw {
      height: 0;
      border-top: 2px dashed #64748b;
      border-radius: 0;
      background: transparent;
    }

    .map-legend-icon {
      display: grid;
      place-items: center;
      width: 18px;
      height: 18px;
      flex: none;
      border-radius: 50%;
      background: #64748b;
      color: #ffffff;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.25);
    }

    .map-legend-icon svg {
      display: block;
      width: 11px;
      height: 11px;
    }

    .map-legend-icon.start,
    .map-legend-icon.charging {
      background: var(--tm-teal);
    }

    .map-legend-icon.end,
    .map-legend-icon.refueling {
      background: var(--tm-blue);
    }

    .map-legend-icon.charging_refueling {
      background: linear-gradient(135deg, var(--tm-teal), var(--tm-blue));
    }

    .map-legend-icon.stop {
      width: 14px;
      height: 14px;
      background: #64748b;
    }

    .map-legend-icon.stop svg {
      width: 7px;
      height: 7px;
    }

    .map-legend-icon.split {
      background: #f59e0b;
    }

    .map-canvas.split-mode,
    .map-canvas.split-mode .maplibregl-canvas {
      cursor: crosshair;
    }

    .map-canvas.split-mode .maplibregl-canvas {
      cursor: crosshair !important;
    }

    .tm-map-marker {
      display: grid;
      place-items: center;
      width: 30px;
      height: 30px;
      margin: 0;
      padding: 0;
      border: 2px solid var(--card-background-color, #ffffff);
      border-radius: 999px;
      background: #64748b;
      color: #ffffff;
      box-shadow: 0 4px 12px rgba(15, 23, 42, 0.3);
      cursor: pointer;
      font: inherit;
    }

    .tm-map-marker svg {
      display: block;
      width: 16px;
      height: 16px;
    }

    .tm-map-marker--start {
      background: var(--tm-teal);
      cursor: default;
    }

    .tm-map-marker--end {
      background: var(--tm-blue);
      cursor: default;
    }

    .tm-map-marker--charging {
      background: var(--tm-teal);
    }

    .tm-map-marker--refueling {
      background: var(--tm-blue);
    }

    .tm-map-marker--charging_refueling {
      background: linear-gradient(135deg, var(--tm-teal), var(--tm-blue));
    }

    .tm-map-marker--stop {
      width: 20px;
      height: 20px;
      background: #64748b;
    }

    .tm-map-marker--stop svg {
      width: 10px;
      height: 10px;
    }

    .tm-map-marker--split {
      background: #f59e0b;
      cursor: default;
    }

    .tm-map-marker:focus-visible {
      outline: 2px solid var(--tm-blue);
      outline-offset: 2px;
    }

    .tm-map-popup {
      display: grid;
      gap: 3px;
      color: #1f2933;
      font-size: 0.8rem;
      line-height: 1.4;
    }

    .tm-map-popup strong {
      font-size: 0.85rem;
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

    @media (max-width: 900px) {
      .trips-layout {
        grid-template-columns: minmax(0, 1fr);
      }

      .trips-map-column {
        position: static;
        order: -1;
      }

      .trips-list-column {
        max-height: none;
        overflow: visible;
        padding-right: 0;
      }

      .map-frame {
        height: clamp(300px, 46vh, 460px);
      }
    }

    @media (max-width: 780px) {
      .grid {
        grid-template-columns: minmax(0, 1fr);
      }

      .map-frame.expanded {
        inset: 0;
        border-radius: 0;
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
  `,
    unsafeCSS(maplibreCss),
  ];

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

  connectedCallback(): void {
    super.connectedCallback();
    window.addEventListener("keydown", this._handleKeydown);
    document.addEventListener("fullscreenchange", this._handleFullscreenChange);
    if (this._hasRendered) {
      this.requestUpdate();
    }
  }

  disconnectedCallback(): void {
    window.removeEventListener("keydown", this._handleKeydown);
    document.removeEventListener(
      "fullscreenchange",
      this._handleFullscreenChange,
    );
    if (this._mapExpanded === true || this._isNativeFullscreen()) {
      this._mapExpanded = false;
      if (this._isNativeFullscreen()) {
        void document.exitFullscreen().catch(() => undefined);
      }
    }
    this._destroyMap();
    super.disconnectedCallback();
  }

  private _isNativeFullscreen(): boolean {
    const shadowFullscreen =
      this.renderRoot instanceof ShadowRoot
        ? this.renderRoot.fullscreenElement
        : null;
    return Boolean(document.fullscreenElement || shadowFullscreen);
  }

  private _enterMapFullscreen(): void {
    const frame =
      this.renderRoot.querySelector<HTMLElement>(".map-frame");
    this._mapExpanded = true;
    if (!frame || typeof frame.requestFullscreen !== "function") {
      return;
    }
    frame.requestFullscreen().catch(() => {
      // CSS full-viewport overlay remains active as fallback.
    });
  }

  private async _exitMapFullscreen(): Promise<void> {
    if (this._isNativeFullscreen()) {
      try {
        await document.exitFullscreen();
      } catch {
        // The state below still closes the fallback overlay.
      }
    }
    this._mapExpanded = false;
  }

  private async _toggleMapFullscreen(): Promise<void> {
    if (this._mapExpanded === true) {
      await this._exitMapFullscreen();
    } else {
      this._enterMapFullscreen();
    }
  }

  protected updated(changedProperties: PropertyValues): void {
    super.updated(changedProperties);
    this._hasRendered = true;
    if (changedProperties.has("hass") && this.hass !== undefined) {
      if (!this._vehiclesRequested) {
        this._vehiclesRequested = true;
        void this._loadVehicles();
      }
      if (!this._mapSettingsRequested) {
        this._mapSettingsRequested = true;
        void this._loadMapSettings();
      }
    }
    this._syncMap();
  }

  private async _loadMapSettings(): Promise<void> {
    const callApi = this.hass?.callApi;
    if (typeof callApi !== "function") {
      this._mapSettings = { ...DEFAULT_MAP_SETTINGS };
      this._matchingSettings = { ...DEFAULT_MATCHING_SETTINGS };
      return;
    }
    try {
      const response = (await callApi.call(
        this.hass,
        "GET",
        "tourmetry/settings",
      )) as SettingsResponse;
      const map = response?.map;
      if (
        map &&
        typeof map.style_url === "string" &&
        map.style_url.length > 0
      ) {
        this._mapSettings = map;
      } else {
        this._mapSettings = { ...DEFAULT_MAP_SETTINGS };
      }
      const matching = response?.matching;
      if (matching && typeof matching === "object") {
        this._matchingSettings = {
          ...DEFAULT_MATCHING_SETTINGS,
          ...matching,
        };
      } else {
        this._matchingSettings = { ...DEFAULT_MATCHING_SETTINGS };
      }
    } catch {
      this._mapSettings = { ...DEFAULT_MAP_SETTINGS };
      this._matchingSettings = { ...DEFAULT_MATCHING_SETTINGS };
    }
    if (this._journeyDetail) {
      this._maybeAutoMatchJourney(this._journeyDetail);
    }
  }

  private _syncMap(): void {
    const container =
      this.renderRoot.querySelector<HTMLElement>("#tourmetry-map");
    if (!container) {
      if (this._tripMap) {
        this._destroyMap();
      }
      return;
    }
    const settings = this._mapSettings;
    const styleUrl = settings?.style_url;
    if (!settings || !styleUrl) {
      return;
    }
    if (!this._tripMap || this._tripMapContainer !== container) {
      this._destroyMap();
      this._tripMapContainer = container;
      this._tripMap = new TourmetryTripMap(
        container,
        {
          styleUrl,
          customAttribution:
            settings.preset === false ? settings.attribution : undefined,
        },
        (active) => {
          this._mapFallback = active;
        },
        (position) => this._handleMapClick(position),
      );
      this._appliedMapJourney = undefined;
      this._appliedMapStateKey = undefined;
    }
    const stateKey = this._mapStateKey();
    if (
      this._appliedMapJourney !== this._mapJourney ||
      this._appliedMapStateKey !== stateKey
    ) {
      this._appliedMapJourney = this._mapJourney;
      this._appliedMapStateKey = stateKey;
      this._tripMap.setData(this._buildMapData(this._mapJourney));
    }
  }

  private _mapStateKey(): string {
    return `${this._showRawTrack === true ? "1" : "0"}:${
      this._splitModeLegId ?? ""
    }:${this._splitPreview?.timestamp ?? ""}`;
  }

  private _destroyMap(): void {
    if (this._tripMap) {
      this._tripMap.destroy();
      this._tripMap = undefined;
    }
    this._tripMapContainer = undefined;
    this._appliedMapJourney = undefined;
    this._appliedMapStateKey = undefined;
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
      await this._selectVehicle(this.vehicles[0].id);
    }
  }

  private async _selectVehicle(vehicleId: string): Promise<void> {
    if (
      this._journeyMatchingRunning === true ||
      this._journeyActionRunning === true ||
      this._syncRunning === true
    ) {
      return;
    }
    const changed = this._selectedVehicleId !== vehicleId;
    this._selectedVehicleId = vehicleId;
    if (changed) {
      this._selectedJourneyId = undefined;
      this._journeyDetail = undefined;
      this._journeyDetailError = false;
      this._journeyActionError = false;
      this._journeyMatchingErrors = [];
      this._journeys = undefined;
      this._journeysTotal = undefined;
      this._journeysHasMore = false;
      this._journeysLoadingMore = false;
      this._lastSync = undefined;
      this._splitPointLegId = undefined;
      this._splitPointValue = undefined;
      this._cancelMapSplit();
      this._mapRequestId++;
      this._mapJourney = undefined;
      this._mapLoading = false;
      this._mapFallback = false;
    }
    await this._loadJourneys(vehicleId, true);
  }

  private _lengthUnitLabel(): string {
    return this._imperial() ? "mi" : "km";
  }

  private _journeyQuery(limit: number, offset: number): string {
    const params = new URLSearchParams({
      limit: String(limit),
      offset: String(offset),
    });
    const filters = this._appliedJourneyFilters;
    if (filters.from) {
      params.set("from", filters.from);
    }
    if (filters.to) {
      params.set("to", filters.to);
    }
    if (typeof filters.minDistanceM === "number") {
      params.set("min_distance_m", String(filters.minDistanceM));
    }
    if (typeof filters.maxDistanceM === "number") {
      params.set("max_distance_m", String(filters.maxDistanceM));
    }
    return params.toString();
  }

  private _hasActiveJourneyFilters(): boolean {
    const filters = this._appliedJourneyFilters;
    return Boolean(
      filters.from ||
        filters.to ||
        typeof filters.minDistanceM === "number" ||
        typeof filters.maxDistanceM === "number",
    );
  }

  private _localDateBoundaryIso(value: string, addDay: boolean): string | null {
    if (!value) {
      return null;
    }
    const parts = value.split("-").map(Number);
    if (parts.length !== 3 || parts.some((part) => !Number.isFinite(part))) {
      return null;
    }
    const date = new Date(parts[0], parts[1] - 1, parts[2], 0, 0, 0, 0);
    if (Number.isNaN(date.getTime())) {
      return null;
    }
    if (addDay) {
      date.setDate(date.getDate() + 1);
    }
    return date.toISOString();
  }

  private _parseFilterLength(value: string): number | null | undefined {
    const text = value.trim().replace(",", ".");
    if (!text) {
      return null;
    }
    const parsed = Number(text);
    if (!Number.isFinite(parsed) || parsed < 0) {
      return undefined;
    }
    return parsed * (this._imperial() ? 1609.344 : 1000);
  }

  private _buildJourneyFilterParams(): {
    filters?: JourneyFilters;
    error?: string;
  } {
    const from = (this._filterFrom ?? "").trim();
    const to = (this._filterTo ?? "").trim();
    if (from && to && from > to) {
      return { error: "invalid_date_range" };
    }
    const fromIso = from ? this._localDateBoundaryIso(from, false) : null;
    const toIso = to ? this._localDateBoundaryIso(to, true) : null;
    if ((from && !fromIso) || (to && !toIso)) {
      return { error: "invalid_date_range" };
    }
    const minDistanceM = this._parseFilterLength(this._filterMin ?? "");
    const maxDistanceM = this._parseFilterLength(this._filterMax ?? "");
    if (minDistanceM === undefined || maxDistanceM === undefined) {
      return { error: "invalid_length" };
    }
    if (
      typeof minDistanceM === "number" &&
      typeof maxDistanceM === "number" &&
      minDistanceM > maxDistanceM
    ) {
      return { error: "invalid_length_range" };
    }
    const filters: JourneyFilters = {};
    if (fromIso) {
      filters.from = fromIso;
    }
    if (toIso) {
      filters.to = toIso;
    }
    if (typeof minDistanceM === "number") {
      filters.minDistanceM = minDistanceM;
    }
    if (typeof maxDistanceM === "number") {
      filters.maxDistanceM = maxDistanceM;
    }
    return { filters };
  }

  private async _applyJourneyFilters(): Promise<void> {
    if (
      this._journeysLoading === true ||
      this._syncRunning === true ||
      this._journeyActionRunning === true ||
      this._journeyMatchingRunning === true
    ) {
      return;
    }
    const built = this._buildJourneyFilterParams();
    if (built.error || !built.filters) {
      this._filterError = built.error ?? "invalid_date_range";
      return;
    }
    this._appliedJourneyFilters = built.filters;
    this._filterError = undefined;
    if (this._selectedVehicleId) {
      await this._loadJourneys(
        this._selectedVehicleId,
        false,
        JOURNEY_PAGE_SIZE,
      );
    }
  }

  private async _resetJourneyFilters(): Promise<void> {
    if (
      this._journeysLoading === true ||
      this._syncRunning === true ||
      this._journeyActionRunning === true ||
      this._journeyMatchingRunning === true
    ) {
      return;
    }
    this._filterFrom = "";
    this._filterTo = "";
    this._filterMin = "";
    this._filterMax = "";
    this._filterError = undefined;
    this._appliedJourneyFilters = {};
    if (this._selectedVehicleId) {
      await this._loadJourneys(
        this._selectedVehicleId,
        false,
        JOURNEY_PAGE_SIZE,
      );
    }
  }

  private async _loadJourneys(
    vehicleId: string,
    allowAutoSync = false,
    limit = JOURNEY_PAGE_SIZE,
  ): Promise<void> {
    const requestId = ++this._journeysRequestId;
    this._journeysLoading = true;
    this._journeysLoadingMore = false;
    this._journeysError = false;

    const callApi = this.hass?.callApi;
    if (typeof callApi !== "function") {
      if (requestId === this._journeysRequestId) {
        this._journeys = [];
        this._journeysTotal = 0;
        this._journeysHasMore = false;
        this._lastSync = null;
        this._journeysLoading = false;
      }
      return;
    }

    let failed = false;
    try {
      const response = (await callApi.call(
        this.hass,
        "GET",
        `tourmetry/vehicles/${encodeURIComponent(
          vehicleId,
        )}/journeys?${this._journeyQuery(limit, 0)}`,
      )) as JourneysResponse;
      if (
        requestId !== this._journeysRequestId ||
        this._selectedVehicleId !== vehicleId
      ) {
        return;
      }
      if (response?.error) {
        throw new Error(response.error);
      }
      const journeys = Array.isArray(response?.journeys)
        ? response.journeys
        : [];
      const total =
        typeof response?.total === "number" ? response.total : journeys.length;
      this._journeys = journeys;
      this._journeysTotal = total;
      this._journeysHasMore =
        typeof response?.has_more === "boolean"
          ? response.has_more
          : journeys.length < total;
      this._lastSync = response?.last_sync ?? null;
      this._syncError = false;
      if (
        this._selectedJourneyId &&
        !journeys.some((journey) => journey.id === this._selectedJourneyId)
      ) {
        this._selectedJourneyId = undefined;
        this._journeyDetail = undefined;
        this._journeyDetailLoading = false;
        this._journeyDetailError = false;
      }
    } catch {
      failed = true;
      if (
        requestId === this._journeysRequestId &&
        this._selectedVehicleId === vehicleId
      ) {
        this._journeysError = true;
      }
    } finally {
      if (requestId === this._journeysRequestId) {
        this._journeysLoading = false;
      }
    }

    if (
      !failed &&
      allowAutoSync &&
      requestId === this._journeysRequestId &&
      this._selectedVehicleId === vehicleId &&
      (this._journeys?.length ?? 0) === 0 &&
      this._lastSync == null &&
      !this._autoSyncAttempted.has(vehicleId)
    ) {
      this._autoSyncAttempted.add(vehicleId);
      await this._syncVehicle(vehicleId);
    }

    if (this._selectedVehicleId === vehicleId) {
      this._ensureMapPreview(vehicleId);
    }
  }

  private _ensureMapPreview(vehicleId: string): void {
    if (this._selectedVehicleId !== vehicleId) {
      return;
    }
    const journeys = this._journeys ?? [];
    if (journeys.length === 0) {
      if (this._mapJourney) {
        this._mapJourney = undefined;
        this._mapLoading = false;
      }
      return;
    }
    if (this._selectedJourneyId || this._journeyActionRunning) {
      return;
    }
    const current = this._mapJourney;
    if (
      current &&
      current.vehicle_id === vehicleId &&
      journeys.some((journey) => journey.id === current.id)
    ) {
      return;
    }
    if (this._mapLoading === true) {
      return;
    }
    void this._loadMapJourney(journeys[0].id);
  }

  private async _loadMapJourney(journeyId: string): Promise<void> {
    const callApi = this.hass?.callApi;
    const vehicleId = this._selectedVehicleId;
    if (!vehicleId || typeof callApi !== "function") {
      return;
    }
    const requestId = ++this._mapRequestId;
    this._mapLoading = true;
    try {
      const response = (await callApi.call(
        this.hass,
        "GET",
        `tourmetry/journeys/${encodeURIComponent(journeyId)}`,
      )) as JourneyDetailResponse;
      if (
        requestId !== this._mapRequestId ||
        this._selectedVehicleId !== vehicleId
      ) {
        return;
      }
      if (response?.error) {
        throw new Error(response.error);
      }
      this._mapJourney = response;
    } catch {
      if (
        requestId === this._mapRequestId &&
        this._selectedVehicleId === vehicleId &&
        this._mapJourney?.vehicle_id !== vehicleId
      ) {
        this._mapJourney = undefined;
      }
    } finally {
      if (requestId === this._mapRequestId) {
        this._mapLoading = false;
      }
    }
  }

  private async _refreshJourneys(vehicleId: string): Promise<void> {
    const loadedCount = this._journeys?.length ?? 0;
    const limit = Math.min(
      JOURNEY_MAX_PAGE_SIZE,
      Math.max(JOURNEY_PAGE_SIZE, loadedCount + 2),
    );
    await this._loadJourneys(vehicleId, false, limit);
  }

  private async _loadMoreJourneys(): Promise<void> {
    const vehicleId = this._selectedVehicleId;
    const callApi = this.hass?.callApi;
    if (
      !vehicleId ||
      !callApi ||
      this._journeysHasMore !== true ||
      this._journeysLoading === true ||
      this._journeysLoadingMore === true ||
      this._syncRunning === true
    ) {
      return;
    }

    const requestId = this._journeysRequestId;
    const offset = this._journeys?.length ?? 0;
    this._journeysLoadingMore = true;
    this._journeysError = false;
    try {
      const response = (await callApi.call(
        this.hass,
        "GET",
        `tourmetry/vehicles/${encodeURIComponent(
          vehicleId,
        )}/journeys?${this._journeyQuery(JOURNEY_PAGE_SIZE, offset)}`,
      )) as JourneysResponse;
      if (
        requestId !== this._journeysRequestId ||
        this._selectedVehicleId !== vehicleId
      ) {
        return;
      }
      if (response?.error) {
        throw new Error(response.error);
      }
      const page = Array.isArray(response?.journeys) ? response.journeys : [];
      const existing = this._journeys ?? [];
      const existingIds = new Set(existing.map((journey) => journey.id));
      const appended = page.filter((journey) => !existingIds.has(journey.id));
      this._journeys = [...existing, ...appended];
      this._journeysTotal =
        typeof response?.total === "number"
          ? response.total
          : this._journeys.length;
      this._journeysHasMore =
        typeof response?.has_more === "boolean"
          ? response.has_more
          : this._journeys.length < this._journeysTotal;
    } catch {
      if (
        requestId === this._journeysRequestId &&
        this._selectedVehicleId === vehicleId
      ) {
        this._journeysError = true;
      }
    } finally {
      if (
        requestId === this._journeysRequestId &&
        this._selectedVehicleId === vehicleId
      ) {
        this._journeysLoadingMore = false;
      }
    }
  }

  private async _syncVehicle(vehicleId: string): Promise<void> {
    if (this._syncRunning || this._journeyMatchingRunning) {
      return;
    }
    const callApi = this.hass?.callApi;
    if (typeof callApi !== "function") {
      return;
    }

    this._syncRunning = true;
    this._syncError = false;
    let success = false;
    try {
      const response = (await callApi.call(
        this.hass,
        "POST",
        `tourmetry/vehicles/${encodeURIComponent(vehicleId)}/sync`,
      )) as SyncResponse;
      if (response?.error) {
        throw new Error(response.error);
      }
      success = true;
      if (response?.last_sync) {
        this._lastSync = response.last_sync;
      }
    } catch {
      if (this._selectedVehicleId === vehicleId) {
        this._syncError = true;
      }
    } finally {
      this._syncRunning = false;
    }

    if (success && this._selectedVehicleId === vehicleId) {
      await this._refreshJourneys(vehicleId);
      if (this._selectedJourneyId) {
        await this._loadJourneyDetail(this._selectedJourneyId);
      } else {
        this._ensureMapPreview(vehicleId);
      }
    }
  }

  private async _toggleJourneyDetail(journeyId: string): Promise<void> {
    if (
      this._journeyActionRunning === true ||
      this._journeyMatchingRunning === true ||
      this._syncRunning === true
    ) {
      return;
    }
    if (this._selectedJourneyId === journeyId) {
      this._selectedJourneyId = undefined;
      this._journeyDetail = undefined;
      this._journeyDetailLoading = false;
      this._journeyDetailError = false;
      this._journeyActionError = false;
      this._journeyMatchingErrors = [];
      this._splitPointLegId = undefined;
      this._splitPointValue = undefined;
      this._cancelMapSplit();
      this._mapRequestId++;
      this._mapLoading = false;
      return;
    }
    await this._loadJourneyDetail(journeyId);
  }

  private async _loadJourneyDetail(journeyId: string): Promise<void> {
    this._selectedJourneyId = journeyId;
    this._journeyDetailLoading = true;
    this._journeyDetailError = false;
    this._journeyActionError = false;
    this._journeyMatchingErrors = [];
    this._splitPointLegId = undefined;
    this._splitPointValue = undefined;
    this._cancelMapSplit();
    const mapRequestId = ++this._mapRequestId;
    this._mapLoading = true;

    const callApi = this.hass?.callApi;
    if (typeof callApi !== "function") {
      this._journeyDetailLoading = false;
      this._journeyDetailError = true;
      this._mapLoading = false;
      return;
    }

    try {
      const response = (await callApi.call(
        this.hass,
        "GET",
        `tourmetry/journeys/${encodeURIComponent(journeyId)}`,
      )) as JourneyDetailResponse;
      if (this._selectedJourneyId !== journeyId) {
        return;
      }
      if (response?.error) {
        throw new Error(response.error);
      }
      this._journeyDetail = response;
      this._mapJourney = response;
      this._maybeAutoMatchJourney(response);
    } catch {
      if (this._selectedJourneyId === journeyId) {
        this._journeyDetail = undefined;
        this._journeyDetailError = true;
      }
    } finally {
      if (this._selectedJourneyId === journeyId) {
        this._journeyDetailLoading = false;
      }
      if (mapRequestId === this._mapRequestId) {
        this._mapLoading = false;
      }
    }
  }

  private _maybeAutoMatchJourney(detail: JourneyDetailResponse): void {
    if (!this._matchingReady()) {
      return;
    }
    if (this._matchingSettings?.trigger !== "on_open") {
      return;
    }
    if (this._selectedJourneyId !== detail.id) {
      return;
    }
    if (detail.matching?.needs_match !== true) {
      return;
    }
    const key = `${detail.id}:${detail.matching?.legs_matched ?? 0}:${
      detail.matching?.legs_total ?? 0
    }:${detail.matching?.status ?? ""}`;
    if (this._autoMatchAttempted.has(key)) {
      return;
    }
    this._autoMatchAttempted.add(key);
    void this._matchJourney();
  }

  private async _matchJourney(): Promise<void> {
    const journeyId = this._selectedJourneyId;
    const detail = this._journeyDetail;
    const vehicleId = this._selectedVehicleId ?? detail?.vehicle_id;
    const callApi = this.hass?.callApi;
    if (
      !journeyId ||
      !callApi ||
      !this._matchingReady() ||
      this._journeyMatchingRunning === true ||
      this._journeyActionRunning === true ||
      this._syncRunning === true
    ) {
      return;
    }

    this._cancelMapSplit();
    const force = detail?.matching?.all_matched === true;
    this._journeyMatchingRunning = true;
    this._journeyMatchingErrors = [];
    try {
      const response = (await callApi.call(
        this.hass,
        "POST",
        `tourmetry/journeys/${encodeURIComponent(journeyId)}/match`,
        { force },
      )) as MatchResponse;
      if (this._selectedJourneyId !== journeyId) {
        return;
      }
      if (response?.error) {
        this._journeyMatchingErrors = [this._matchErrorText(response.error)];
        return;
      }
      const errors = [
        ...new Set(
          (response?.result?.legs ?? [])
            .map((leg, index) =>
              leg.error ? this._matchLegErrorText(leg, index) : null,
            )
            .filter((message): message is string => Boolean(message)),
        ),
      ];
      this._journeyMatchingErrors = errors;
      if (response?.journey) {
        this._journeyDetail = response.journey;
        this._mapJourney = response.journey;
        if (vehicleId) {
          await this._refreshJourneys(vehicleId);
        }
      }
    } catch {
      if (this._selectedJourneyId === journeyId) {
        this._journeyMatchingErrors = [this._matchErrorText("generic")];
      }
    } finally {
      this._journeyMatchingRunning = false;
    }
  }

  private _chronologicalJourneys(): Journey[] {
    return [...(this._journeys ?? [])].sort((a, b) =>
      a.start.localeCompare(b.start),
    );
  }

  private _neighborJourney(direction: -1 | 1): Journey | undefined {
    const chronological = this._chronologicalJourneys();
    const index = chronological.findIndex(
      (journey) => journey.id === this._selectedJourneyId,
    );
    return index >= 0 ? chronological[index + direction] : undefined;
  }

  private async _mergeJourney(direction: -1 | 1): Promise<void> {
    const currentId = this._selectedJourneyId;
    const detail = this._journeyDetail;
    const neighborId =
      direction < 0
        ? detail?.previous_journey_id
        : detail?.next_journey_id;
    const neighbor = neighborId
      ? { id: neighborId }
      : this._neighborJourney(direction);
    const vehicleId = this._selectedVehicleId ?? detail?.vehicle_id;
    const callApi = this.hass?.callApi;
    if (
      !currentId ||
      !neighbor ||
      !callApi ||
      this._journeyActionRunning ||
      this._journeyMatchingRunning ||
      this._syncRunning
    ) {
      return;
    }

    this._journeyActionRunning = true;
    this._journeyActionError = false;
    try {
      const response = (await callApi.call(
        this.hass,
        "POST",
        "tourmetry/journeys/merge",
        { journey_ids: [currentId, neighbor.id] },
      )) as MergeResponse;
      if (response?.error) {
        throw new Error(response.error);
      }
      const mergedId = response?.journey?.id ?? currentId;
      if (vehicleId) {
        await this._refreshJourneys(vehicleId);
      }
      await this._loadJourneyDetail(mergedId);
    } catch {
      this._journeyActionError = true;
    } finally {
      this._journeyActionRunning = false;
    }
  }

  private async _splitJourney(): Promise<void> {
    const journeyId = this._selectedJourneyId;
    const vehicleId =
      this._selectedVehicleId ?? this._journeyDetail?.vehicle_id;
    const callApi = this.hass?.callApi;
    if (
      !journeyId ||
      !callApi ||
      this._journeyActionRunning ||
      this._journeyMatchingRunning ||
      this._syncRunning
    ) {
      return;
    }

    this._journeyActionRunning = true;
    this._journeyActionError = false;
    try {
      const response = (await callApi.call(
        this.hass,
        "POST",
        `tourmetry/journeys/${encodeURIComponent(journeyId)}/split`,
      )) as SplitResponse;
      if (response?.error) {
        throw new Error(response.error);
      }
      const firstId = response?.journeys?.[0]?.id;
      if (vehicleId) {
        await this._refreshJourneys(vehicleId);
      }
      const nextId = firstId ?? this._journeys?.[0]?.id;
      if (nextId) {
        await this._loadJourneyDetail(nextId);
      }
    } catch {
      this._journeyActionError = true;
    } finally {
      this._journeyActionRunning = false;
    }
  }

  private _handleSplitPointChange(legId: string, event: Event): void {
    const select = event.target as HTMLSelectElement | null;
    const value = select?.value ?? "";
    this._splitPointLegId = value ? legId : undefined;
    this._splitPointValue = value || undefined;
  }

  private async _splitLeg(
    legId: string,
    options: { stopId?: string; splitAt?: string },
  ): Promise<void> {
    const journeyId = this._selectedJourneyId;
    const vehicleId =
      this._selectedVehicleId ?? this._journeyDetail?.vehicle_id;
    const callApi = this.hass?.callApi;
    if (
      !journeyId ||
      !callApi ||
      this._journeyActionRunning ||
      this._journeyMatchingRunning ||
      this._syncRunning
    ) {
      return;
    }

    const payload: Record<string, string> = { leg_id: legId };
    if (options.stopId) {
      payload.stop_id = options.stopId;
    } else if (options.splitAt) {
      payload.split_at = options.splitAt;
    } else {
      return;
    }

    this._journeyActionRunning = true;
    this._journeyActionError = false;
    try {
      const response = (await callApi.call(
        this.hass,
        "POST",
        `tourmetry/journeys/${encodeURIComponent(journeyId)}/split-leg`,
        payload,
      )) as SplitResponse;
      if (response?.error) {
        throw new Error(response.error);
      }
      const firstId = response?.journeys?.[0]?.id;
      if (vehicleId) {
        await this._refreshJourneys(vehicleId);
      }
      this._splitPointLegId = undefined;
      this._splitPointValue = undefined;
      this._cancelMapSplit();
      const nextId = firstId ?? this._journeys?.[0]?.id;
      if (nextId) {
        await this._loadJourneyDetail(nextId);
      }
    } catch {
      this._journeyActionError = true;
    } finally {
      this._journeyActionRunning = false;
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

  private _locale(): string {
    return this.language === "de" ? "de-DE" : "en-GB";
  }

  private _imperial(): boolean {
    return this.hass?.config?.unit_system?.length === "mi";
  }

  private _formatNumber(value: number, digits = 1): string {
    return new Intl.NumberFormat(this._locale(), {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }).format(value);
  }

  private _formatDistance(distanceM?: number | null): string {
    if (typeof distanceM !== "number" || !Number.isFinite(distanceM)) {
      return this.copy.notAvailable;
    }
    if (this._imperial()) {
      return `${this._formatNumber(distanceM / 1609.344, 1)} mi`;
    }
    return `${this._formatNumber(distanceM / 1000, 1)} km`;
  }

  private _formatDuration(seconds?: number | null): string {
    if (typeof seconds !== "number" || !Number.isFinite(seconds)) {
      return this.copy.notAvailable;
    }
    const totalMinutes = Math.max(0, Math.round(seconds / 60));
    if (totalMinutes < 1) {
      return this.language === "de" ? "< 1 Min." : "< 1 min";
    }
    const hours = Math.floor(totalMinutes / 60);
    const minutes = totalMinutes % 60;
    if (hours === 0) {
      return `${minutes} min`;
    }
    if (minutes === 0) {
      return this.language === "de" ? `${hours} Std.` : `${hours} h`;
    }
    return this.language === "de"
      ? `${hours} Std. ${minutes} Min.`
      : `${hours} h ${minutes} min`;
  }

  private _formatElectricConsumption(value?: number | null): string {
    if (typeof value !== "number" || !Number.isFinite(value)) {
      return this.copy.notAvailable;
    }
    if (this._imperial()) {
      return `${this._formatNumber(value * 1.609344, 1)} kWh/100 mi`;
    }
    return `${this._formatNumber(value, 1)} kWh/100 km`;
  }

  private _formatFuelConsumption(value?: number | null): string {
    if (
      typeof value !== "number" ||
      !Number.isFinite(value) ||
      value <= 0
    ) {
      return this.copy.notAvailable;
    }
    if (this._imperial()) {
      return `${this._formatNumber(235.214583 / value, 1)} mpg`;
    }
    return `${this._formatNumber(value, 1)} l/100 km`;
  }

  private _formatEnergy(kwh: number): string {
    return `${this._formatNumber(kwh, 1)} kWh`;
  }

  private _formatFuelVolume(liters: number): string {
    if (this._imperial()) {
      return `${this._formatNumber(liters * 0.264172, 2)} gal`;
    }
    return `${this._formatNumber(liters, 1)} l`;
  }

  private _distanceSourceLabel(source?: string | null): string {
    if (source === "odometer") {
      return this.copy.tripSourceOdometer;
    }
    if (source === "matched") {
      return this.copy.tripSourceMatched;
    }
    if (source === "gps") {
      return this.copy.tripSourceGps;
    }
    if (source === "mixed") {
      return this.copy.tripSourceMixed;
    }
    return this.copy.notAvailable;
  }

  private _formatTime(timestamp: string): string {
    const date = new Date(timestamp);
    if (Number.isNaN(date.getTime())) {
      return timestamp;
    }
    return date.toLocaleTimeString(this._locale(), {
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  private _formatSplitTime(timestamp: string): string {
    const date = new Date(timestamp);
    if (Number.isNaN(date.getTime())) {
      return timestamp;
    }
    return date.toLocaleTimeString(this._locale(), {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  }

  private _formatDayHeading(timestamp: string): string {
    const date = new Date(timestamp);
    if (Number.isNaN(date.getTime())) {
      return timestamp;
    }
    const text = date.toLocaleDateString(this._locale(), {
      weekday: "long",
      day: "2-digit",
      month: "long",
      year: "numeric",
    });
    return text.charAt(0).toUpperCase() + text.slice(1);
  }

  private _dayKey(timestamp: string): string {
    const date = new Date(timestamp);
    if (Number.isNaN(date.getTime())) {
      return timestamp.slice(0, 10);
    }
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${date.getFullYear()}-${month}-${day}`;
  }

  private _formatJourneyRange(journey: Journey): string {
    const start = new Date(journey.start);
    const end = new Date(journey.end);
    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
      return `${journey.start} – ${journey.end}`;
    }
    if (this._dayKey(journey.start) === this._dayKey(journey.end)) {
      return `${this._formatDayHeading(journey.start)} · ${this._formatTime(
        journey.start,
      )} – ${this._formatTime(journey.end)}`;
    }
    return `${this._formatTimestamp(journey.start)} – ${this._formatTimestamp(
      journey.end,
    )}`;
  }

  private _journeyConsumption(journey: Journey): string {
    const parts: string[] = [];
    if (
      typeof journey.electric_consumption_kwh_100km === "number" &&
      Number.isFinite(journey.electric_consumption_kwh_100km)
    ) {
      parts.push(
        this._formatElectricConsumption(
          journey.electric_consumption_kwh_100km,
        ),
      );
    }
    if (
      typeof journey.fuel_consumption_l_100km === "number" &&
      Number.isFinite(journey.fuel_consumption_l_100km)
    ) {
      parts.push(
        this._formatFuelConsumption(journey.fuel_consumption_l_100km),
      );
    }
    return parts.length > 0 ? parts.join(" · ") : this.copy.notAvailable;
  }

  private _legConsumption(leg: JourneyLeg): string {
    const parts: string[] = [];
    if (
      typeof leg.electric_consumption_kwh_100km === "number" &&
      Number.isFinite(leg.electric_consumption_kwh_100km)
    ) {
      parts.push(
        this._formatElectricConsumption(leg.electric_consumption_kwh_100km),
      );
    }
    if (
      typeof leg.fuel_consumption_l_100km === "number" &&
      Number.isFinite(leg.fuel_consumption_l_100km)
    ) {
      parts.push(this._formatFuelConsumption(leg.fuel_consumption_l_100km));
    }
    return parts.length > 0 ? parts.join(" · ") : this.copy.notAvailable;
  }

  private _stopKindLabel(stop: JourneyStop): string {
    if (stop.kind === "charging") {
      return this.copy.tripStopCharging;
    }
    if (stop.kind === "refueling") {
      return this.copy.tripStopRefueling;
    }
    if (stop.kind === "charging_refueling") {
      return this.copy.tripStopBoth;
    }
    return this.copy.tripStopLabel;
  }

  private _stopKindClass(stop: JourneyStop): string {
    if (
      stop.kind === "charging" ||
      stop.kind === "refueling" ||
      stop.kind === "charging_refueling"
    ) {
      return stop.kind;
    }
    return "stop";
  }

  private _isServiceStop(stop: JourneyStop): boolean {
    return (
      stop.kind === "charging" ||
      stop.kind === "refueling" ||
      stop.kind === "charging_refueling"
    );
  }

  private _isNotableStop(stop: JourneyStop): boolean {
    return (
      stop.kind !== undefined && stop.kind !== "stop"
    ) || stop.duration_s >= STOP_NOTABLE_MIN_DURATION_S;
  }

  private _formatStopRange(stop: JourneyStop): string {
    if (this._dayKey(stop.start) === this._dayKey(stop.end)) {
      return `${this._formatTime(stop.start)} – ${this._formatTime(stop.end)}`;
    }
    return `${this._formatTimestamp(stop.start)} – ${this._formatTimestamp(
      stop.end,
    )}`;
  }

  private _stopValues(stop: JourneyStop): string[] {
    const values: string[] = [];
    if (
      typeof stop.electric_gain_kwh === "number" &&
      Number.isFinite(stop.electric_gain_kwh)
    ) {
      const percent =
        typeof stop.electric_gain_pct === "number"
          ? ` (${this._formatNumber(stop.electric_gain_pct, 0)} %)`
          : "";
      values.push(`+${this._formatEnergy(stop.electric_gain_kwh)}${percent}`);
    } else if (
      typeof stop.electric_gain_pct === "number" &&
      Number.isFinite(stop.electric_gain_pct)
    ) {
      values.push(`+${this._formatNumber(stop.electric_gain_pct, 0)} %`);
    }
    if (
      typeof stop.fuel_gain_l === "number" &&
      Number.isFinite(stop.fuel_gain_l)
    ) {
      const percent =
        typeof stop.fuel_gain_pct === "number"
          ? ` (${this._formatNumber(stop.fuel_gain_pct, 0)} %)`
          : "";
      values.push(`+${this._formatFuelVolume(stop.fuel_gain_l)}${percent}`);
    } else if (
      typeof stop.fuel_gain_pct === "number" &&
      Number.isFinite(stop.fuel_gain_pct)
    ) {
      values.push(`+${this._formatNumber(stop.fuel_gain_pct, 0)} %`);
    }
    if (
      typeof stop.charging_power_kw === "number" &&
      Number.isFinite(stop.charging_power_kw)
    ) {
      values.push(
        `${this.copy.tripApprox} ${this._formatNumber(
          stop.charging_power_kw,
          0,
        )} kW`,
      );
    }
    values.push(this._formatDuration(stop.duration_s));
    return values;
  }

  private _journeyShowsElectric(journey: Journey): boolean {
    const type =
      journey.vehicle_type ??
      this.vehicles?.find((vehicle) => vehicle.id === journey.vehicle_id)
        ?.vehicle_type ??
      "";
    if (type === "ev" || type === "phev") {
      return true;
    }
    return (journey.legs ?? []).some(
      (leg) =>
        leg.electric_energy_kwh != null ||
        leg.electric_consumption_kwh_100km != null,
    );
  }

  private _journeyShowsFuel(journey: Journey): boolean {
    const type =
      journey.vehicle_type ??
      this.vehicles?.find((vehicle) => vehicle.id === journey.vehicle_id)
        ?.vehicle_type ??
      "";
    if (type === "ice" || type === "phev") {
      return true;
    }
    return (journey.legs ?? []).some(
      (leg) =>
        leg.fuel_consumed_l != null ||
        leg.fuel_consumption_l_100km != null,
    );
  }

  private _renderVehicleSwitcher() {
    const copy = this.copy;
    const vehicles = this.vehicles ?? [];
    if (vehicles.length === 0) {
      return nothing;
    }
    return html`
      <div
        class="vehicle-switcher"
        role="group"
        aria-label=${copy.vehicleSelectorLabel}
      >
        ${vehicles.map((vehicle) => {
          const active = this._selectedVehicleId === vehicle.id;
          const typeLabel =
            copy.vehicleTypes[vehicle.vehicle_type ?? ""] ??
            vehicle.vehicle_type ??
            "";
          return html`
            <button
              class="vehicle-pill ${active ? "active" : ""}"
              type="button"
              aria-pressed=${active ? "true" : "false"}
              @click=${() => void this._selectVehicle(vehicle.id)}
            >
              <span class="vehicle-pill-name">${vehicle.name}</span>
              ${typeLabel
                ? html`<span class="vehicle-pill-type">${typeLabel}</span>`
                : nothing}
            </button>
          `;
        })}
      </div>
    `;
  }

  private _renderExpandedJourney(journeyId: string) {
    const copy = this.copy;
    const detail = this._journeyDetail;
    if (this._journeyDetailLoading === true && detail?.id !== journeyId) {
      return html`
        <div class="trip-detail">
          ${this._journeyActionRunning === true
            ? html`<p class="trips-status">${copy.tripActionRunning}</p>`
            : nothing}
          <p class="trips-status">${copy.tripsLoading}</p>
        </div>
      `;
    }
    if (this._journeyDetailError === true) {
      return html`
        <div class="trip-detail">
          <p class="trips-status trips-error">${copy.tripsError}</p>
        </div>
      `;
    }
    if (detail?.id === journeyId) {
      return this._renderJourneyDetail(detail);
    }
    return nothing;
  }

  private _matchingStatusText(journey: JourneyDetailResponse): {
    text: string;
    matched: boolean;
  } {
    const copy = this.copy;
    if (this._journeyMatchingRunning === true) {
      return { text: copy.matchingStatusRunning, matched: false };
    }
    const matching = journey.matching;
    const total = matching?.legs_total ?? journey.legs?.length ?? 0;
    const matched = matching?.legs_matched ?? 0;
    const provider = this._providerLabel(
      matching?.provider ?? this._matchingSettings?.provider,
    );
    if (matching?.all_matched === true || matching?.status === "matched") {
      return { text: copy.matchingStatusMatched(provider), matched: true };
    }
    if (matched > 0 || matching?.status === "partial") {
      return {
        text: copy.matchingStatusPartial(matched, total),
        matched: matched > 0,
      };
    }
    if (matching?.status === "stale") {
      return { text: copy.matchingStatusStale, matched: false };
    }
    return { text: copy.matchingStatusGps, matched: false };
  }

  private _renderJourneyDetail(journey: JourneyDetailResponse) {
    const copy = this.copy;
    const previousId =
      journey.previous_journey_id ??
      this._neighborJourney(-1)?.id ??
      null;
    const nextId =
      journey.next_journey_id ?? this._neighborJourney(1)?.id ?? null;
    const legs = [...(journey.legs ?? [])].sort((a, b) =>
      a.start.localeCompare(b.start),
    );
    const stops = journey.stops ?? [];
    const qualityNotes = [...new Set(journey.quality ?? [])].map(
      (code) => copy.tripQualityLabels[code] ?? code,
    );
    const showElectric = this._journeyShowsElectric(journey);
    const showFuel = this._journeyShowsFuel(journey);
    const actionBusy =
      this._journeyActionRunning === true ||
      this._journeyMatchingRunning === true ||
      this._syncRunning === true;
    const canMerge = previousId !== null || nextId !== null;
    const canSplit = journey.merged === true || legs.length > 1;
    const matchingReady = this._matchingReady();
    const matchingStatus = this._matchingStatusText(journey);
    const matchingErrors = [
      ...new Set(this._journeyMatchingErrors ?? []),
    ].filter((code) => code.length > 0);
    const matchingAllMatched = journey.matching?.all_matched === true;
    const hasMatchedLeg = legs.some(
      (leg) => leg.matching?.status === "matched",
    );
    const splitLeg = legs.find((leg) => leg.id === this._splitModeLegId);
    const splitPreview =
      splitLeg && this._splitPreview?.legId === splitLeg.id
        ? this._splitPreview
        : undefined;

    return html`
      <div class="trip-detail">
        ${this._journeyActionRunning === true
          ? html`<p class="trips-status">${copy.tripActionRunning}</p>`
          : nothing}
        ${this._journeyActionError === true
          ? html`<p class="trips-status trips-error">
              ${copy.tripActionError}
            </p>`
          : nothing}
        <div class="trip-detail-head">
          <div>
            <h3>${this._formatJourneyRange(journey)}</h3>
            <p class="trip-detail-sub">
              ${journey.vehicle_name ?? ""}
              ${journey.merged
                ? html`<span class="journey-badge"
                    >${copy.tripMergedBadge}</span
                  >`
                : nothing}
            </p>
          </div>
        </div>

        ${canMerge || canSplit
          ? html`
              <div class="trip-actions">
                ${previousId !== null
                  ? html`
                      <button
                        class="ghost-button"
                        type="button"
                        ?disabled=${actionBusy}
                        @click=${() => void this._mergeJourney(-1)}
                      >
                        ${copy.tripMergePrevious}
                      </button>
                    `
                  : nothing}
                ${nextId !== null
                  ? html`
                      <button
                        class="ghost-button"
                        type="button"
                        ?disabled=${actionBusy}
                        @click=${() => void this._mergeJourney(1)}
                      >
                        ${copy.tripMergeNext}
                      </button>
                    `
                  : nothing}
                ${canSplit
                  ? html`
                      <button
                        class="ghost-button"
                        type="button"
                        ?disabled=${actionBusy}
                        @click=${() => void this._splitJourney()}
                      >
                        ${copy.tripSplit}
                      </button>
                    `
                  : nothing}
              </div>
            `
          : nothing}
        ${matchingReady
          ? html`
              <div class="matching-bar">
                <div class="matching-info">
                  <span class="matching-title">${copy.matchingTitle}</span>
                  <span
                    class="matching-status ${matchingStatus.matched
                      ? "matched"
                      : ""}"
                    >${matchingStatus.text}</span
                  >
                </div>
                <div class="matching-actions">
                  ${hasMatchedLeg
                    ? html`
                        <button
                          class="ghost-button small-button"
                          type="button"
                          aria-pressed=${this._showRawTrack === true
                            ? "true"
                            : "false"}
                          @click=${() => this._toggleRawTrack()}
                        >
                          ${this._showRawTrack === true
                            ? copy.rawTrackHide
                            : copy.rawTrackShow}
                        </button>
                      `
                    : nothing}
                  <button
                    class="ghost-button small-button"
                    type="button"
                    ?disabled=${actionBusy}
                    @click=${() => void this._matchJourney()}
                  >
                    ${this._journeyMatchingRunning === true
                      ? copy.matchingStatusRunning
                      : matchingAllMatched
                        ? copy.matchingRematchButton
                        : copy.matchingButton}
                  </button>
                </div>
              </div>
              ${matchingErrors.length > 0
                ? html`
                    <ul class="matching-errors">
                      ${matchingErrors.map(
                        (message) => html`<li>${message}</li>`,
                      )}
                    </ul>
                  `
                : nothing}
            `
          : nothing}
        ${splitLeg
          ? html`
              <div class="split-map-bar">
                <div class="split-map-info">
                  <span class="split-map-title">${copy.splitMapTitle}</span>
                  <span class="split-map-status">
                    ${splitPreview
                      ? copy.splitMapPreview(
                          this._formatSplitTime(splitPreview.timestamp),
                        )
                      : this._splitHint
                        ? ""
                        : copy.splitMapHint}
                  </span>
                </div>
                <div class="matching-actions">
                  ${splitPreview
                    ? html`
                        <button
                          class="ghost-button small-button"
                          type="button"
                          ?disabled=${actionBusy}
                          @click=${() =>
                            void this._splitLeg(splitLeg.id, {
                              splitAt: splitPreview.timestamp,
                            })}
                        >
                          ${copy.splitMapConfirm}
                        </button>
                      `
                    : nothing}
                  <button
                    class="ghost-button small-button"
                    type="button"
                    @click=${() => this._cancelMapSplit()}
                  >
                    ${copy.splitMapCancel}
                  </button>
                </div>
                ${this._splitHint
                  ? html`<p class="split-map-error">
                      ${this._splitHintText(this._splitHint)}
                    </p>`
                  : nothing}
              </div>
            `
          : nothing}

        <div class="metric-grid">
          <div class="metric-tile">
            <div class="metric-label">${copy.tripDistance}</div>
            <div class="metric-value">
              ${this._formatDistance(journey.distance_m)}
            </div>
            <div class="metric-sub">
              ${this._distanceSourceLabel(journey.distance_source)}
            </div>
          </div>
          <div class="metric-tile">
            <div class="metric-label">${copy.tripTotalDuration}</div>
            <div class="metric-value">
              ${this._formatDuration(journey.total_duration_s)}
            </div>
          </div>
          <div class="metric-tile">
            <div class="metric-label">${copy.tripDrivingDuration}</div>
            <div class="metric-value">
              ${this._formatDuration(journey.driving_duration_s)}
            </div>
          </div>
          ${showElectric
            ? html`
                <div class="metric-tile">
                  <div class="metric-label">
                    ${copy.tripElectricConsumption}
                  </div>
                  <div class="metric-value">
                    ${this._formatElectricConsumption(
                      journey.electric_consumption_kwh_100km,
                    )}
                  </div>
                  <div class="metric-sub">
                    ${typeof journey.electric_energy_kwh === "number"
                      ? this._formatEnergy(journey.electric_energy_kwh)
                      : copy.notAvailable}${journey.electric_estimated
                      ? ` · ${copy.tripEstimated}`
                      : ""}
                  </div>
                </div>
              `
            : nothing}
          ${showFuel
            ? html`
                <div class="metric-tile">
                  <div class="metric-label">${copy.tripFuelConsumption}</div>
                  <div class="metric-value">
                    ${this._formatFuelConsumption(
                      journey.fuel_consumption_l_100km,
                    )}
                  </div>
                  <div class="metric-sub">
                    ${typeof journey.fuel_consumed_l === "number"
                      ? this._formatFuelVolume(journey.fuel_consumed_l)
                      : copy.notAvailable}${journey.fuel_estimated
                      ? ` · ${copy.tripEstimated}`
                      : ""}
                  </div>
                </div>
              `
            : nothing}
        </div>

        ${qualityNotes.length > 0
          ? html`
              <div class="trip-quality">
                <h4>${copy.tripQuality}</h4>
                <ul>
                  ${qualityNotes.map((note) => html`<li>${note}</li>`)}
                </ul>
              </div>
            `
          : nothing}
        ${legs.length > 0
          ? html`
              <div class="trip-timeline">
                <h4>${copy.tripTimeline}</h4>
                <div class="timeline">
                  ${legs.map((leg, index) => {
                    const internalStops = (leg.stops ?? []).filter((stop) =>
                      this._isNotableStop(stop),
                    );
                    const candidatePoints = (leg.track ?? []).slice(1, -2);
                    return html`
                      <div class="timeline-row">
                        <div class="timeline-main">
                          <span class="timeline-kind"
                            >${copy.tripLegLabel(index + 1)}</span
                          >
                          <span class="timeline-time"
                            >${this._formatTime(leg.start)} –
                            ${this._formatTime(leg.end)}</span
                          >
                        </div>
                        <div class="timeline-values">
                          <span>${this._formatDistance(leg.distance_m)}</span>
                          <span>${this._formatDuration(leg.duration_s)}</span>
                          <span>${this._legConsumption(leg)}</span>
                        </div>
                      </div>
                      ${internalStops.length > 0 || candidatePoints.length > 0
                        ? html`
                            <details class="leg-split">
                              <summary>${copy.tripSplitLegTitle}</summary>
                              <div class="leg-split-section">
                                <div class="leg-split-controls">
                                  <button
                                    class="ghost-button small-button"
                                    type="button"
                                    ?disabled=${actionBusy}
                                    @click=${() =>
                                      this._startMapSplit(leg.id)}
                                  >
                                    ${copy.tripSplitOnMap}
                                  </button>
                                </div>
                              </div>
                              ${internalStops.length > 0
                                ? html`
                                    <div class="leg-split-section">
                                      <span class="leg-split-label"
                                        >${copy.tripSplitStopOptions}</span
                                      >
                                      <div class="leg-stops">
                                        ${internalStops.map(
                                          (stop) => html`
                                            <div
                                              class="timeline-row stop-row leg-stop-row ${this._stopKindClass(
                                                stop,
                                              )}"
                                            >
                                              <div class="timeline-main">
                                                <span class="timeline-kind"
                                                  >${this._stopKindLabel(
                                                    stop,
                                                  )}</span
                                                >
                                                <span class="timeline-time"
                                                  >${this._formatStopRange(
                                                    stop,
                                                  )}</span
                                                >
                                              </div>
                                              <div class="timeline-values">
                                                ${this._stopValues(stop).map(
                                                  (value) =>
                                                    html`<span>${value}</span>`,
                                                )}
                                                ${stop.id
                                                  ? html`
                                                      <button
                                                        class="ghost-button small-button"
                                                        type="button"
                                                        ?disabled=${actionBusy}
                                                        @click=${() =>
                                                          void this._splitLeg(
                                                            leg.id,
                                                            {
                                                              stopId:
                                                                stop.id ??
                                                                undefined,
                                                            },
                                                          )}
                                                      >
                                                        ${copy.tripSplitAtStop}
                                                      </button>
                                                    `
                                                  : nothing}
                                              </div>
                                            </div>
                                          `,
                                        )}
                                      </div>
                                    </div>
                                  `
                                : nothing}
                              ${candidatePoints.length > 0
                                ? html`
                                    <div class="leg-split-section">
                                      <span class="leg-split-label"
                                        >${copy.tripSplitByPoint}</span
                                      >
                                      <div class="leg-split-controls">
                                        <select
                                          class="split-point-select"
                                          @change=${(event: Event) =>
                                            this._handleSplitPointChange(
                                              leg.id,
                                              event,
                                            )}
                                        >
                                          <option value="">
                                            ${copy.tripSplitPointPlaceholder}
                                          </option>
                                          ${candidatePoints.map((point) => {
                                            const value = point[0];
                                            const selected =
                                              this._splitPointLegId ===
                                                leg.id &&
                                              this._splitPointValue === value;
                                            return html`
                                              <option
                                                value=${value}
                                                ?selected=${selected}
                                              >
                                                ${this._formatTime(value)} ·
                                                ${point[1].toFixed(5)},
                                                ${point[2].toFixed(5)}
                                              </option>
                                            `;
                                          })}
                                        </select>
                                        <button
                                          class="ghost-button small-button"
                                          type="button"
                                          ?disabled=${actionBusy ||
                                          this._splitPointLegId !== leg.id ||
                                          !this._splitPointValue}
                                          @click=${() =>
                                            this._splitLeg(leg.id, {
                                              splitAt:
                                                this._splitPointValue ??
                                                undefined,
                                            })}
                                        >
                                          ${copy.tripSplitAtPoint}
                                        </button>
                                      </div>
                                    </div>
                                  `
                                : nothing}
                            </details>
                          `
                        : nothing}
                      ${index < legs.length - 1 && stops[index]
                        ? html`
                            <div
                              class="timeline-row stop-row ${this._stopKindClass(
                                stops[index],
                              )}"
                            >
                              <div class="timeline-main">
                                <span class="timeline-kind"
                                  >${this._stopKindLabel(stops[index])}</span
                                >
                                <span class="timeline-time"
                                  >${this._formatStopRange(stops[index])}</span
                                >
                              </div>
                              <div class="timeline-values">
                                ${this._stopValues(stops[index]).map(
                                  (value) => html`<span>${value}</span>`,
                                )}
                              </div>
                            </div>
                          `
                        : nothing}
                    `;
                  })}
                </div>
              </div>
            `
          : nothing}
      </div>
    `;
  }

  private _legEndpoint(
    leg: JourneyLeg,
    start: boolean,
  ): [number, number] | null {
    const point = start ? leg.start_point : leg.end_point;
    if (Array.isArray(point) && point.length >= 2) {
      const latitude = Number(point[0]);
      const longitude = Number(point[1]);
      if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
        return [longitude, latitude];
      }
    }
    const track = leg.track ?? [];
    const raw = start ? track[0] : track[track.length - 1];
    if (Array.isArray(raw) && raw.length >= 3) {
      const latitude = Number(raw[1]);
      const longitude = Number(raw[2]);
      if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
        return [longitude, latitude];
      }
    }
    return null;
  }

  private _stopCoordinates(stop: JourneyStop): [number, number] | null {
    if (Array.isArray(stop.start_point) && stop.start_point.length >= 2) {
      const latitude = Number(stop.start_point[0]);
      const longitude = Number(stop.start_point[1]);
      if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
        return [longitude, latitude];
      }
    }
    if (
      typeof stop.latitude === "number" &&
      typeof stop.longitude === "number" &&
      Number.isFinite(stop.latitude) &&
      Number.isFinite(stop.longitude)
    ) {
      return [stop.longitude, stop.latitude];
    }
    return null;
  }

  private _buildMapData(
    journey?: JourneyDetailResponse,
  ): TripMapData | undefined {
    if (!journey) {
      return undefined;
    }
    const legs = [...(journey.legs ?? [])].sort((a, b) =>
      a.start.localeCompare(b.start),
    );
    const lines: TripMapRouteLine[] = [];
    const splitActive = this._splitModeLegId !== undefined;
    legs.forEach((leg, index) => {
      const dimmed = splitActive && this._splitModeLegId !== leg.id;
      const rawCoordinates: [number, number][] = [];
      for (const point of leg.track ?? []) {
        if (Array.isArray(point) && point.length >= 3) {
          const latitude = Number(point[1]);
          const longitude = Number(point[2]);
          if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
            rawCoordinates.push([longitude, latitude]);
          }
        }
      }
      const matchedCoordinates: [number, number][] = [];
      if (leg.matching?.status === "matched") {
        for (const point of leg.matching.geometry ?? []) {
          if (Array.isArray(point) && point.length >= 2) {
            const latitude = Number(point[0]);
            const longitude = Number(point[1]);
            if (Number.isFinite(latitude) && Number.isFinite(longitude)) {
              matchedCoordinates.push([longitude, latitude]);
            }
          }
        }
      }
      const color = ROUTE_COLORS[index % ROUTE_COLORS.length];
      if (matchedCoordinates.length >= 2) {
        lines.push({
          coordinates: matchedCoordinates,
          color,
          source: "matched",
          kind: "route",
          dimmed,
        });
        if (this._showRawTrack === true && rawCoordinates.length >= 2) {
          lines.push({
            coordinates: rawCoordinates,
            color,
            source: "gps",
            kind: "raw",
            dimmed,
          });
        }
      } else if (rawCoordinates.length >= 2) {
        lines.push({
          coordinates: rawCoordinates,
          color,
          source: "gps",
          kind: "route",
          dimmed,
        });
      }
    });

    const markers: TripMapMarkerData[] = [];
    if (legs.length > 0) {
      const start = this._legEndpoint(legs[0], true);
      if (start) {
        markers.push({
          longitude: start[0],
          latitude: start[1],
          icon: "start",
          title: this.copy.mapStart,
          lines: [],
        });
      }
      const end = this._legEndpoint(legs[legs.length - 1], false);
      if (end) {
        markers.push({
          longitude: end[0],
          latitude: end[1],
          icon: "end",
          title: this.copy.mapEnd,
          lines: [],
        });
      }
    }

    const seenStopIds = new Set<string>();
    const addStopMarker = (stop: JourneyStop): void => {
      if (stop.id) {
        if (seenStopIds.has(stop.id)) {
          return;
        }
        seenStopIds.add(stop.id);
      }
      const coordinates = this._stopCoordinates(stop);
      if (!coordinates) {
        return;
      }
      const kindClass = this._stopKindClass(stop);
      const icon: TripMapIcon =
        kindClass === "charging" ||
        kindClass === "refueling" ||
        kindClass === "charging_refueling"
          ? kindClass
          : "stop";
      markers.push({
        longitude: coordinates[0],
        latitude: coordinates[1],
        icon,
        title: this._stopKindLabel(stop),
        lines: [
          this._formatStopRange(stop),
          this._stopValues(stop).join(" · "),
        ],
      });
    };
    for (const stop of journey.stops ?? []) {
      addStopMarker(stop);
    }
    for (const leg of legs) {
      for (const stop of leg.stops ?? []) {
        if (this._isServiceStop(stop)) {
          addStopMarker(stop);
        }
      }
    }
    const preview = this._splitPreview;
    if (
      preview &&
      preview.legId === this._splitModeLegId &&
      legs.some((leg) => leg.id === preview.legId)
    ) {
      markers.push({
        longitude: preview.longitude,
        latitude: preview.latitude,
        icon: "split",
        title: this.copy.splitMapMarkerTitle,
        lines: [this._formatSplitTime(preview.timestamp)],
      });
    }
    return { lines, markers };
  }

  private _renderMap() {
    const copy = this.copy;
    const journeys = this._journeys ?? [];
    const mapJourney = this._mapJourney;
    const loading =
      this._mapLoading === true ||
      (this._journeysLoading === true && !mapJourney);
    const mapData = this._buildMapData(mapJourney);
    const legendIcons = new Set(
      (mapData?.markers ?? []).map((marker) => marker.icon),
    );
    const legend: { key: string; label: string; icon?: unknown }[] = [];
    const routeSources = new Set(
      (mapData?.lines ?? []).map((line) => line.source ?? "gps"),
    );
    if (routeSources.has("matched")) {
      legend.push({ key: "route-matched", label: copy.mapLegendMatched });
    }
    if (routeSources.has("gps")) {
      legend.push({ key: "route-gps", label: copy.mapLegendGps });
    }
    if (legendIcons.has("start")) {
      legend.push({
        key: "start",
        label: copy.mapStart,
        icon: startMarkerIcon,
      });
    }
    if (legendIcons.has("end")) {
      legend.push({
        key: "end",
        label: copy.mapEnd,
        icon: endMarkerIcon,
      });
    }
    if (legendIcons.has("charging")) {
      legend.push({
        key: "charging",
        label: copy.tripStopCharging,
        icon: chargingMarkerIcon,
      });
    }
    if (legendIcons.has("refueling")) {
      legend.push({
        key: "refueling",
        label: copy.tripStopRefueling,
        icon: refuelingMarkerIcon,
      });
    }
    if (legendIcons.has("charging_refueling")) {
      legend.push({
        key: "charging_refueling",
        label: copy.tripStopBoth,
        icon: chargingMarkerIcon,
      });
    }
    if (legendIcons.has("stop")) {
      legend.push({
        key: "stop",
        label: copy.tripStopLabel,
        icon: stopMarkerIcon,
      });
    }
    if (legendIcons.has("split")) {
      legend.push({
        key: "split",
        label: copy.splitMapMarkerTitle,
        icon: splitMarkerIcon,
      });
    }
    return html`
      <div class="map-wrap">
        <div class="map-frame ${this._mapExpanded === true ? "expanded" : ""}">
          <div
            id="tourmetry-map"
            class="map-canvas ${this._splitModeLegId !== undefined
              ? "split-mode"
              : ""}"
            role="region"
            aria-label=${copy.mapLabel}
          ></div>
          <button
            class="map-expand-button"
            type="button"
            aria-label=${this._mapExpanded === true
              ? copy.mapCollapse
              : copy.mapExpand}
            title=${this._mapExpanded === true
              ? copy.mapCollapse
              : copy.mapExpand}
            aria-pressed=${this._mapExpanded === true ? "true" : "false"}
            @click=${() => void this._toggleMapFullscreen()}
          >
            ${this._mapExpanded === true ? closeIcon : expandIcon}
          </button>
          ${loading
            ? html`<div class="map-chip">${copy.mapLoading}</div>`
            : nothing}
          ${!mapJourney && !loading
            ? html`
                <div class="map-overlay">
                  ${journeys.length > 0 ? copy.mapEmpty : copy.tripsEmpty}
                </div>
              `
            : nothing}
          ${this._mapFallback === true
            ? html`
                <div class="map-fallback-note">
                  ${copy.mapFallback}${this._mapSettings?.attribution
                    ? ` · ${this._mapSettings.attribution}`
                    : ""}
                </div>
              `
            : nothing}
        </div>
        ${legend.length > 0
          ? html`
              <div class="map-legend">
                ${legend.map(
                  (item) => html`
                    <span class="map-legend-item">
                      ${item.key.startsWith("route")
                        ? html`<span
                            class="map-legend-line ${item.key ===
                            "route-gps"
                              ? "raw"
                              : "matched"}"
                          ></span>`
                        : html`<span
                            class="map-legend-icon ${item.key}"
                            aria-hidden="true"
                            >${item.icon}</span
                          >`}
                      <span>${item.label}</span>
                    </span>
                  `,
                )}
              </div>
            `
          : nothing}
      </div>
    `;
  }

  private _renderFilters() {
    const copy = this.copy;
    const unit = this._lengthUnitLabel();
    const busy =
      this._journeysLoading === true ||
      this._syncRunning === true ||
      this._journeyActionRunning === true ||
      this._journeyMatchingRunning === true;
    const filterError = this._filterError
      ? copy.filterErrors[this._filterError] ?? copy.filterErrors.invalid_date_range
      : null;
    const handleInput = (
      field: "_filterFrom" | "_filterTo" | "_filterMin" | "_filterMax",
      event: Event,
    ): void => {
      const value = (event.target as HTMLInputElement | null)?.value ?? "";
      this[field] = value;
      if (this._filterError) {
        this._filterError = undefined;
      }
    };
    return html`
      <div class="trip-filters">
        <div class="filter-row">
          <label class="filter-field">
            <span>${copy.filterFrom}</span>
            <input
              class="filter-input"
              type="date"
              .value=${this._filterFrom ?? ""}
              @input=${(event: Event) => handleInput("_filterFrom", event)}
            />
          </label>
          <label class="filter-field">
            <span>${copy.filterTo}</span>
            <input
              class="filter-input"
              type="date"
              .value=${this._filterTo ?? ""}
              @input=${(event: Event) => handleInput("_filterTo", event)}
            />
          </label>
          <label class="filter-field">
            <span>${copy.filterLengthFrom(unit)}</span>
            <input
              class="filter-input filter-input-number"
              type="number"
              min="0"
              step="0.1"
              inputmode="decimal"
              .value=${this._filterMin ?? ""}
              @input=${(event: Event) => handleInput("_filterMin", event)}
            />
          </label>
          <label class="filter-field">
            <span>${copy.filterLengthTo(unit)}</span>
            <input
              class="filter-input filter-input-number"
              type="number"
              min="0"
              step="0.1"
              inputmode="decimal"
              .value=${this._filterMax ?? ""}
              @input=${(event: Event) => handleInput("_filterMax", event)}
            />
          </label>
          <div class="filter-actions">
            <button
              class="ghost-button small-button"
              type="button"
              ?disabled=${busy}
              @click=${() => void this._applyJourneyFilters()}
            >
              ${copy.filterApply}
            </button>
            <button
              class="ghost-button small-button"
              type="button"
              ?disabled=${busy}
              @click=${() => void this._resetJourneyFilters()}
            >
              ${copy.filterReset}
            </button>
          </div>
        </div>
        ${filterError
          ? html`<p class="filter-error">${filterError}</p>`
          : nothing}
      </div>
    `;
  }

  private _renderJourneys() {
    const copy = this.copy;
    const vehicleId = this._selectedVehicleId;
    const journeys = this._journeys ?? [];
    const syncBusy =
      this._syncRunning === true ||
      this._journeyActionRunning === true ||
      this._journeyMatchingRunning === true;
    const selectedInList =
      this._selectedJourneyId !== undefined &&
      journeys.some((journey) => journey.id === this._selectedJourneyId);

    const header = html`
      <div class="trips-head">
        <p>${copy.tripsHint}</p>
        ${vehicleId
          ? html`
              <button
                class="ghost-button"
                type="button"
                ?disabled=${syncBusy}
                @click=${() => void this._syncVehicle(vehicleId)}
              >
                ${copy.tripsSync}
              </button>
            `
          : nothing}
      </div>
      ${vehicleId ? this._renderFilters() : nothing}
    `;

    if (!vehicleId) {
      return html`
        <div class="trips-panel">
          ${header}
          <p class="trips-status">${copy.vehiclesEmpty}</p>
        </div>
      `;
    }

    if (
      (this._journeysLoading === true || this._syncRunning === true) &&
      journeys.length === 0
    ) {
      return html`
        <div class="trips-panel">
          ${header}
          <p class="trips-status">
            ${this._syncRunning === true
              ? copy.tripsSyncing
              : copy.tripsLoading}
          </p>
        </div>
      `;
    }

    if (
      (this._journeysError === true || this._syncError === true) &&
      journeys.length === 0
    ) {
      return html`
        <div class="trips-panel">
          ${header}
          <p class="trips-status trips-error">
            ${this._syncError === true ? copy.tripsSyncError : copy.tripsError}
          </p>
        </div>
      `;
    }

    if (journeys.length === 0) {
      return html`
        <div class="trips-panel">
          ${header}
          <div class="trips-empty">
            <p>
              ${this._hasActiveJourneyFilters()
                ? copy.tripsNoMatches
                : copy.tripsEmpty}
            </p>
          </div>
        </div>
      `;
    }

    const groups: { key: string; label: string; journeys: Journey[] }[] = [];
    for (const journey of journeys) {
      const key = this._dayKey(journey.start);
      let group = groups.find((item) => item.key === key);
      if (!group) {
        group = {
          key,
          label: this._formatDayHeading(journey.start),
          journeys: [],
        };
        groups.push(group);
      }
      group.journeys.push(journey);
    }

    const lastSyncText =
      this._lastSync == null
        ? copy.tripsNeverSynced
        : copy.tripsLastSync(this._formatTimestamp(this._lastSync));
    const countText =
      typeof this._journeysTotal === "number"
        ? copy.tripsCount(journeys.length, this._journeysTotal)
        : "";
    const statusText = [lastSyncText, countText]
      .filter((part) => part.length > 0)
      .join(" · ");

    return html`
      <div class="trips-panel">
        ${header}
        ${this._syncRunning === true || this._journeysLoading === true
          ? html`
              <p class="trips-status">
                ${this._syncRunning === true
                  ? copy.tripsSyncing
                  : copy.tripsLoading}
              </p>
            `
          : html`<p class="trips-status">${statusText}</p>`}
        ${this._journeysError === true
          ? html`<p class="trips-status trips-error">${copy.tripsError}</p>`
          : nothing}
        ${this._syncError === true
          ? html`<p class="trips-status trips-error">
              ${copy.tripsSyncError}
            </p>`
          : nothing}

        <div class="journey-groups">
          ${groups.map(
            (group) => html`
              <div class="day-group">
                <h3 class="day-heading">${group.label}</h3>
                <div class="journey-list">
                  ${group.journeys.map((journey) => {
                    const selected =
                      this._selectedJourneyId === journey.id;
                    const active = this._mapJourney?.id === journey.id;
                    const previousStop =
                      journey.previous_stop &&
                      this._isServiceStop(journey.previous_stop)
                        ? journey.previous_stop
                        : null;
                    return html`
                      <div class="journey-entry">
                        <button
                          class="journey-item ${active ? "active" : ""}${selected
                            ? " selected"
                            : ""}"
                          type="button"
                          aria-expanded=${selected ? "true" : "false"}
                          @click=${() =>
                            void this._toggleJourneyDetail(journey.id)}
                        >
                          <span class="journey-main">
                            <span class="journey-time"
                              >${this._formatTime(journey.start)} –
                              ${this._formatTime(journey.end)}</span
                            >
                            <span class="journey-meta">
                              <span
                                >${copy.tripLegs(
                                  journey.legs?.length ?? 1,
                                )}</span
                              >
                              ${active
                                ? html`<span class="journey-badge map-badge"
                                    >${copy.tripMapBadge}</span
                                  >`
                                : nothing}
                              ${journey.merged
                                ? html`<span class="journey-badge"
                                    >${copy.tripMergedBadge}</span
                                  >`
                                : nothing}
                            </span>
                          </span>
                          <span class="journey-metrics">
                            <span class="journey-metric">
                              <span class="journey-metric-label"
                                >${copy.tripDistance}</span
                              >
                              <span class="journey-metric-value"
                                >${this._formatDistance(
                                  journey.distance_m,
                                )}</span
                              >
                            </span>
                            <span class="journey-metric">
                              <span class="journey-metric-label"
                                >${copy.tripTotalDuration}</span
                              >
                              <span class="journey-metric-value"
                                >${this._formatDuration(
                                  journey.total_duration_s,
                                )}</span
                              >
                            </span>
                            <span class="journey-metric">
                              <span class="journey-metric-label"
                                >${copy.tripConsumption}</span
                              >
                              <span class="journey-metric-value"
                                >${this._journeyConsumption(journey)}</span
                              >
                            </span>
                          </span>
                        </button>
                        ${selected
                          ? this._renderExpandedJourney(journey.id)
                          : nothing}
                      </div>
                      ${previousStop
                        ? html`
                            <div
                              class="day-stop-row ${this._stopKindClass(
                                previousStop,
                              )}"
                            >
                              <div class="day-stop-main">
                                <span class="day-stop-kind"
                                  >${this._stopKindLabel(previousStop)}</span
                                >
                                <span
                                  >${this._formatStopRange(previousStop)}</span
                                >
                              </div>
                              <div class="day-stop-values">
                                ${this._stopValues(previousStop).map(
                                  (value) => html`<span>${value}</span>`,
                                )}
                              </div>
                            </div>
                          `
                        : nothing}
                    `;
                  })}
                </div>
              </div>
            `,
          )}
        </div>

        ${this._selectedJourneyId && !selectedInList
          ? html`
              <div class="journey-entry">
                ${this._renderExpandedJourney(this._selectedJourneyId)}
              </div>
            `
          : nothing}

        ${this._journeysHasMore === true
          ? html`
              <div class="trips-more">
                <button
                  class="ghost-button"
                  type="button"
                  ?disabled=${this._journeysLoadingMore === true ||
                  this._journeysLoading === true ||
                  this._journeyActionRunning === true ||
                  this._syncRunning === true}
                  @click=${() => void this._loadMoreJourneys()}
                >
                  ${this._journeysLoadingMore === true
                    ? copy.tripsLoadingMore
                    : copy.tripsLoadMore}
                </button>
              </div>
            `
          : nothing}
      </div>
    `;
  }

  protected render() {
    const copy = this.copy;
    const version = this.panel?.config?.version ?? DEFAULT_VERSION;
    const repositoryUrl = this.panel?.config?.repository ?? REPOSITORY_URL;
    const hassVersion = this.hass?.config?.version ?? copy.notAvailable;
    const userName = this.hass?.user?.name ?? copy.notAvailable;
    const tripsError =
      this._journeysError === true || this._syncError === true;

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
          <span class="stage-pill">M3</span>
        </header>

        <main>
          <section class="hero">
            <p class="eyebrow">${copy.eyebrow}</p>
            <h1>${copy.heroTitle}</h1>
            <p class="lead">${copy.heroLead}</p>
            <div class="pill-row">
              <span class="status-pill ${tripsError ? "error" : ""}">
                <span class="status-dot" aria-hidden="true"></span>
                ${tripsError ? copy.statusPillError : copy.statusPill}
              </span>
              <span class="chip">Home Assistant</span>
              <span class="chip">M3 · ${version}</span>
            </div>
          </section>

          <section class="grid">
            <article class="card wide-card trips-card">
              <div class="trips-card-head">
                <div class="card-heading">
                  <span class="card-icon next-icon" aria-hidden="true">
                    ${routeIcon}
                  </span>
                  <h2>${copy.tripsTitle}</h2>
                </div>
                ${this._renderVehicleSwitcher()}
              </div>
              ${(this.vehicles?.length ?? 0) > 0
                ? html`
                    <div class="trips-layout">
                      <div class="trips-list-column">
                        ${this._renderJourneys()}
                      </div>
                      <div class="trips-map-column">${this._renderMap()}</div>
                    </div>
                  `
                : this._renderJourneys()}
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
