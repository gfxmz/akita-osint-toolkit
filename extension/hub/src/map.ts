// Mapa wyników narzędzi (Leaflet, lokalnie). Wykrywa kolumnę ze współrzędnymi i rysuje punkty;
// gdy tabela ma kolumnę „skok” (Traceroute), łączy punkty linią w kolejności skoków.
import * as L from "leaflet";
import { el } from "./dom";
import type { ResultTable } from "./types";

const COORD_COLS = ["współrzędne", "wspolrzedne", "gps", "położenie", "szacowane położenie"];
const LAT_COLS = ["szerokość", "lat", "latitude"];
const LON_COLS = ["długość", "lon", "lng", "longitude"];

export interface MapPoint { lat: number; lon: number; label: string; row: string[] }

function parsePair(s: string): [number, number] | null {
  const m = /(-?\d{1,2}(?:\.\d+)?)\s*[,; ]\s*(-?\d{1,3}(?:\.\d+)?)/.exec(s);
  if (!m) return null;
  const lat = Number(m[1]), lon = Number(m[2]);
  return Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && (lat !== 0 || lon !== 0) ? [lat, lon] : null;
}

/** Zwraca punkty z tabeli (puste, jeśli tabela nie zawiera współrzędnych). */
export function pointsFrom(t: ResultTable, rows: string[][] = t.rows): MapPoint[] {
  const cols = t.columns.map((c) => c.toLowerCase());
  const ci = cols.findIndex((c) => COORD_COLS.includes(c));
  const la = cols.findIndex((c) => LAT_COLS.includes(c));
  const lo = cols.findIndex((c) => LON_COLS.includes(c));
  const labelIdx = ["nazwa", "identyfikator", "ip", "element", "źródło", "format", "typ"].map((n) => cols.indexOf(n)).find((i) => i >= 0) ?? 0;
  const out: MapPoint[] = [];
  for (const r of rows) {
    let p: [number, number] | null = null;
    if (ci >= 0) p = parsePair(r[ci] ?? "");
    else if (la >= 0 && lo >= 0) { const a = Number(r[la]), b = Number(r[lo]); if (!Number.isNaN(a) && !Number.isNaN(b) && (a || b)) p = [a, b]; }
    if (p) out.push({ lat: p[0], lon: p[1], label: r[labelIdx] || "(bez nazwy)", row: r });
  }
  return out;
}

let map: L.Map | null = null;

export function renderMap(box: HTMLElement, t: ResultTable, rows: string[][]): number {
  const pts = pointsFrom(t, rows);
  if (!map) {
    map = L.map(box, { zoomControl: true, attributionControl: true, worldCopyJump: true });
    // Podkład CARTO Dark Matter: naturalnie w odcieniach szarości (zgodny z wyglądem HUB).
    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      maxZoom: 19, subdomains: "abcd",
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
    }).addTo(map);
  }
  map.eachLayer((l) => { if (!(l instanceof L.TileLayer)) map?.removeLayer(l); });
  const isRoute = t.columns.some((c) => c.toLowerCase() === "skok");
  const group = L.featureGroup().addTo(map);
  pts.forEach((p, i) => {
    const pop = el("div", { class: "mpop" }, el("b", {}, p.label),
      ...t.columns.map((c, j) => (p.row[j] ? el("div", {}, el("small", {}, c + ": "), p.row[j]!.slice(0, 160)) : null)));
    L.circleMarker([p.lat, p.lon], { radius: isRoute ? 6 : 5, color: "#f5f5f5", weight: 1, fillColor: i === 0 && isRoute ? "#ffffff" : "#a3a3a3", fillOpacity: 0.9 })
      .bindPopup(pop).bindTooltip(el("span", {}, isRoute ? `${p.row[0] ?? i + 1}. ${p.label}` : p.label)).addTo(group);
  });
  if (isRoute && pts.length > 1) L.polyline(pts.map((p) => [p.lat, p.lon] as L.LatLngTuple), { color: "#d4d4d4", weight: 2, dashArray: "6 4" }).addTo(group);
  setTimeout(() => {
    map?.invalidateSize();
    if (pts.length === 1) map?.setView([pts[0]!.lat, pts[0]!.lon], 15);
    else if (pts.length) map?.fitBounds(group.getBounds(), { padding: [30, 30], maxZoom: 16 });
    else map?.setView([52, 19], 5);
  }, 0);
  return pts.length;
}
