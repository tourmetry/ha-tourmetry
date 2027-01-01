import {
  Map as MapLibreMap,
  Marker,
  NavigationControl,
  Popup,
  setWorkerUrl,
  type GeoJSONSource,
} from "maplibre-gl";
import maplibreCss from "maplibre-gl/dist/maplibre-gl.css?inline";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import type { Feature, FeatureCollection, LineString } from "geojson";

setWorkerUrl(workerUrl);

export { maplibreCss };

const ROUTE_SOURCE = "tourmetry-route";
const ROUTE_CASING_LAYER = "tourmetry-route-casing";
const ROUTE_LAYER = "tourmetry-route";
const RAW_ROUTE_SOURCE = "tourmetry-raw-route";
const RAW_ROUTE_LAYER = "tourmetry-raw-route";
const EMPTY_COLLECTION: FeatureCollection = {
  type: "FeatureCollection",
  features: [],
};

const BLANK_STYLE = {
  version: 8,
  sources: {},
  layers: [
    {
      id: "tourmetry-background",
      type: "background",
      paint: { "background-color": "#e8eef1" },
    },
  ],
} as unknown as Parameters<MapLibreMap["setStyle"]>[0];

const MARKER_ICONS: Record<TripMapIcon, string> = {
  start: `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="7" fill="currentColor"/></svg>`,
  end: `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="6" fill="none" stroke="currentColor" stroke-width="3"/></svg>`,
  charging: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2 5 14h6l-1 8 8-12h-6l1-8Z" fill="currentColor"/></svg>`,
  refueling: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2C8.5 7.5 5 11 5 15a7 7 0 0 0 14 0c0-4-3.5-7.5-7-13Z" fill="currentColor"/></svg>`,
  charging_refueling: `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11.5 2 5 13h4.7L9 22l7-12h-4.8l.3-8Z" fill="currentColor"/></svg>`,
  stop: `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="5" fill="currentColor"/></svg>`,
  split: `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5" fill="none" stroke="currentColor" stroke-width="2.4"/><path d="M12 2v5M12 17v5M2 12h5M17 12h5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>`,
};

export type TripMapIcon =
  | "start"
  | "end"
  | "charging"
  | "refueling"
  | "charging_refueling"
  | "stop"
  | "split";

export interface TripMapMarkerData {
  longitude: number;
  latitude: number;
  icon: TripMapIcon;
  title: string;
  lines: string[];
}

export interface TripMapRouteLine {
  coordinates: [number, number][];
  color: string;
  source?: "matched" | "gps";
  kind?: "route" | "raw";
  dimmed?: boolean;
}

export interface TripMapData {
  lines: TripMapRouteLine[];
  markers: TripMapMarkerData[];
}

export interface TripMapSettings {
  styleUrl: string;
  customAttribution?: string;
}

const STYLE_LOAD_TIMEOUT_MS = 12000;

export class TourmetryTripMap {
  private readonly container: HTMLElement;
  private readonly settings: TripMapSettings;
  private readonly onFallback: (active: boolean) => void;
  private readonly onMapClick?: (position: { lng: number; lat: number }) => void;
  private readonly map: MapLibreMap;
  private data?: TripMapData;
  private markers: Marker[] = [];
  private popup?: Popup;
  private styleReady = false;
  private fallbackActive = false;
  private styleAttempt = 0;
  private userInteracted = false;
  private refitTimer?: number;
  private errorHandler?: (event: unknown) => void;
  private resizeObserver?: ResizeObserver;

  private readonly _markUserInteraction = (): void => {
    this.userInteracted = true;
  };

  constructor(
    container: HTMLElement,
    settings: TripMapSettings,
    onFallback: (active: boolean) => void,
    onMapClick?: (position: { lng: number; lat: number }) => void,
  ) {
    this.container = container;
    this.settings = settings;
    this.onFallback = onFallback;
    this.onMapClick = onMapClick;
    this.map = new MapLibreMap({
      container,
      style: settings.styleUrl,
      center: [10.0, 51.0],
      zoom: 5,
      attributionControl: {
        compact: false,
        customAttribution: settings.customAttribution || undefined,
      },
      cooperativeGestures: true,
      fadeDuration: 180,
    });
    this.map.addControl(
      new NavigationControl({ showCompass: false }),
      "top-right",
    );
    if (onMapClick) {
      this.map.on("click", (event) => {
        onMapClick({ lng: event.lngLat.lng, lat: event.lngLat.lat });
      });
    }
    this._beginStyleLoad();

    container.addEventListener("pointerdown", this._markUserInteraction);
    container.addEventListener("wheel", this._markUserInteraction, {
      passive: true,
    });
    container.addEventListener("touchstart", this._markUserInteraction, {
      passive: true,
    });

    if (typeof ResizeObserver !== "undefined") {
      this.resizeObserver = new ResizeObserver(() => {
        this.map.resize();
        if (
          this.userInteracted ||
          !this.styleReady ||
          !this.data ||
          this.container.clientWidth === 0 ||
          this.container.clientHeight === 0
        ) {
          return;
        }
        if (this.refitTimer !== undefined) {
          window.clearTimeout(this.refitTimer);
        }
        this.refitTimer = window.setTimeout(() => {
          this.refitTimer = undefined;
          if (!this.userInteracted && this.styleReady && this.data) {
            this._fitData();
          }
        }, 160);
      });
      this.resizeObserver.observe(container);
    }
  }

  private _beginStyleLoad(): void {
    const attempt = ++this.styleAttempt;
    let settled = false;
    const timeout = window.setTimeout(() => {
      if (!settled && attempt === this.styleAttempt) {
        this._activateFallback(attempt);
      }
    }, STYLE_LOAD_TIMEOUT_MS);

    const cleanup = (): void => {
      window.clearTimeout(timeout);
      if (this.errorHandler) {
        this.map.off("error", this.errorHandler);
        this.errorHandler = undefined;
      }
    };

    const onReady = (): void => {
      if (settled || attempt !== this.styleAttempt || this.fallbackActive) {
        return;
      }
      settled = true;
      cleanup();
      this.styleReady = true;
      this.onFallback(false);
      this._installLayers();
      this._applyData(true);
    };

    const onError = (): void => {
      if (settled || attempt !== this.styleAttempt || this.fallbackActive) {
        return;
      }
      settled = true;
      cleanup();
      this._activateFallback(attempt);
    };

    this.errorHandler = onError;
    this.map.once("load", onReady);
    this.map.once("style.load", onReady);
    this.map.on("error", onError);
  }

  private _activateFallback(attempt: number): void {
    if (
      attempt !== this.styleAttempt ||
      this.fallbackActive ||
      this.styleReady
    ) {
      return;
    }
    this.fallbackActive = true;
    if (this.errorHandler) {
      this.map.off("error", this.errorHandler);
      this.errorHandler = undefined;
    }
    this.onFallback(true);

    const fallbackAttempt = ++this.styleAttempt;
    let settled = false;
    const onReady = (): void => {
      if (settled || fallbackAttempt !== this.styleAttempt) {
        return;
      }
      settled = true;
      this.styleReady = true;
      this._installLayers();
      this._applyData(true);
    };
    this.map.once("style.load", onReady);
    this.map.once("load", onReady);
    this.map.setStyle(BLANK_STYLE, { diff: false });
  }

  private _installLayers(): void {
    if (!this.map || this.map.getSource(ROUTE_SOURCE)) {
      return;
    }
    this.map.addSource(ROUTE_SOURCE, {
      type: "geojson",
      data: EMPTY_COLLECTION,
    });
    this.map.addSource(RAW_ROUTE_SOURCE, {
      type: "geojson",
      data: EMPTY_COLLECTION,
    });
    this.map.addLayer({
      id: ROUTE_CASING_LAYER,
      type: "line",
      source: ROUTE_SOURCE,
      layout: {
        "line-join": "round",
        "line-cap": "round",
      },
      paint: {
        "line-color": "#ffffff",
        "line-width": 7,
        "line-opacity": [
          "case",
          ["==", ["get", "dimmed"], true],
          0.35,
          0.9,
        ],
      },
    });
    this.map.addLayer({
      id: ROUTE_LAYER,
      type: "line",
      source: ROUTE_SOURCE,
      layout: {
        "line-join": "round",
        "line-cap": "round",
      },
      paint: {
        "line-color": ["coalesce", ["get", "color"], "#0f9f8f"],
        "line-width": [
          "case",
          ["==", ["get", "dimmed"], true],
          3,
          4,
        ],
        "line-opacity": [
          "case",
          ["==", ["get", "dimmed"], true],
          0.3,
          1,
        ],
      },
    });
    this.map.addLayer({
      id: RAW_ROUTE_LAYER,
      type: "line",
      source: RAW_ROUTE_SOURCE,
      layout: {
        "line-join": "round",
        "line-cap": "round",
      },
      paint: {
        "line-color": "#475569",
        "line-width": 2,
        "line-dasharray": [2, 2],
        "line-opacity": [
          "case",
          ["==", ["get", "dimmed"], true],
          0.25,
          0.9,
        ],
      },
    });
  }

  setData(data: TripMapData | undefined): void {
    this.data = data;
    this.userInteracted = false;
    if (this.styleReady) {
      this._applyData(true);
    }
  }

  private _applyData(fit: boolean): void {
    if (!this.map || !this.styleReady) {
      return;
    }
    const lines = this.data?.lines ?? [];
    const toFeature = (line: TripMapRouteLine): Feature<LineString> => ({
      type: "Feature",
      properties: { color: line.color, dimmed: line.dimmed === true },
      geometry: {
        type: "LineString",
        coordinates: line.coordinates,
      },
    });
    const routeCollection: FeatureCollection = {
      type: "FeatureCollection",
      features: lines
        .filter(
          (line) => line.kind !== "raw" && line.coordinates.length >= 2,
        )
        .map(toFeature),
    };
    const rawCollection: FeatureCollection = {
      type: "FeatureCollection",
      features: lines
        .filter(
          (line) => line.kind === "raw" && line.coordinates.length >= 2,
        )
        .map(toFeature),
    };
    const source = this.map.getSource(ROUTE_SOURCE) as GeoJSONSource | undefined;
    source?.setData(routeCollection);
    const rawSource = this.map.getSource(RAW_ROUTE_SOURCE) as
      | GeoJSONSource
      | undefined;
    rawSource?.setData(rawCollection);
    this._renderMarkers(this.data?.markers ?? []);
    if (fit) {
      this._fitData();
    }
  }

  private _clearMarkers(): void {
    for (const marker of this.markers) {
      marker.remove();
    }
    this.markers = [];
    this.popup?.remove();
    this.popup = undefined;
  }

  private _renderMarkers(markers: TripMapMarkerData[]): void {
    this._clearMarkers();
    for (const markerData of markers) {
      const element = this._createMarkerElement(markerData);
      const marker = new Marker({ element, anchor: "center" })
        .setLngLat([markerData.longitude, markerData.latitude])
        .addTo(this.map);
      this.markers.push(marker);
    }
  }

  private _createMarkerElement(marker: TripMapMarkerData): HTMLElement {
    const clickable = marker.lines.length > 0;
    const element = document.createElement(clickable ? "button" : "div");
    element.className = `tm-map-marker tm-map-marker--${marker.icon}`;
    element.title = marker.title;
    element.setAttribute("aria-label", marker.title);
    element.innerHTML = MARKER_ICONS[marker.icon];
    if (clickable) {
      (element as HTMLButtonElement).type = "button";
      element.addEventListener("click", (event) => {
        event.stopPropagation();
        this._openPopup(marker);
      });
    }
    return element;
  }

  private _openPopup(marker: TripMapMarkerData): void {
    this.popup?.remove();
    const content = document.createElement("div");
    content.className = "tm-map-popup";
    const title = document.createElement("strong");
    title.textContent = marker.title;
    content.append(title);
    for (const line of marker.lines) {
      const row = document.createElement("div");
      row.textContent = line;
      content.append(row);
    }
    this.popup = new Popup({
      offset: 20,
      closeButton: true,
      maxWidth: "260px",
    })
      .setLngLat([marker.longitude, marker.latitude])
      .setDOMContent(content)
      .addTo(this.map);
  }

  private _fitData(): void {
    if (
      this.container.clientWidth === 0 ||
      this.container.clientHeight === 0
    ) {
      return;
    }
    const coordinates: [number, number][] = [];
    for (const line of this.data?.lines ?? []) {
      coordinates.push(...line.coordinates);
    }
    for (const marker of this.data?.markers ?? []) {
      coordinates.push([marker.longitude, marker.latitude]);
    }
    if (coordinates.length === 0) {
      return;
    }
    let minLon = Infinity;
    let minLat = Infinity;
    let maxLon = -Infinity;
    let maxLat = -Infinity;
    for (const [lon, lat] of coordinates) {
      if (!Number.isFinite(lon) || !Number.isFinite(lat)) {
        continue;
      }
      minLon = Math.min(minLon, lon);
      maxLon = Math.max(maxLon, lon);
      minLat = Math.min(minLat, lat);
      maxLat = Math.max(maxLat, lat);
    }
    if (!Number.isFinite(minLon) || !Number.isFinite(minLat)) {
      return;
    }
    if (minLon === maxLon && minLat === maxLat) {
      this.map.easeTo({
        center: [minLon, minLat],
        zoom: 15,
        duration: 400,
      });
      return;
    }
    const compact = this.container.clientWidth < 560;
    this.map.fitBounds(
      [
        [minLon, minLat],
        [maxLon, maxLat],
      ],
      {
        padding: compact ? 28 : 48,
        maxZoom: 16,
        duration: 400,
      },
    );
  }

  resize(): void {
    this.map.resize();
  }

  destroy(): void {
    if (this.refitTimer !== undefined) {
      window.clearTimeout(this.refitTimer);
      this.refitTimer = undefined;
    }
    this.container.removeEventListener(
      "pointerdown",
      this._markUserInteraction,
    );
    this.container.removeEventListener("wheel", this._markUserInteraction);
    this.container.removeEventListener(
      "touchstart",
      this._markUserInteraction,
    );
    this._clearMarkers();
    this.resizeObserver?.disconnect();
    this.resizeObserver = undefined;
    this.map.remove();
  }
}
