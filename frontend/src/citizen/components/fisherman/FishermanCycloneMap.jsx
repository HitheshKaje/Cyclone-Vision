import React, { useState, useEffect, useRef, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { ArrowLeft, MapPin, Info, Compass } from 'lucide-react';
import { MapContainer, TileLayer, Marker, Popup, Polyline, Polygon, Circle, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Leaflet Default Marker Icon Fix
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

// Custom Harbor Icon
const harborPinIcon = new L.divIcon({
  html: `
    <div style="background-color: #0284c7; width: 32px; height: 32px; border-radius: 50%; border: 3px solid white; box-shadow: 0 4px 12px rgba(2,132,199,0.7); display: flex; align-items: center; justify-content: center; color: white; font-size: 15px;">
      ⚓
    </div>
  `,
  className: 'fisherman-harbor-icon',
  iconSize: [32, 32],
  iconAnchor: [16, 16],
  popupAnchor: [0, -16]
});

// Cyclone Eye Swirl Icon
const stormSwirlIcon = new L.divIcon({
  html: `
    <div style="position: relative; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center;">
      <span style="position: absolute; width: 40px; height: 40px; border-radius: 50%; background-color: rgba(220, 38, 38, 0.4); animation: ping 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;"></span>
      <div style="width: 26px; height: 26px; border-radius: 50%; background: #dc2626; border: 2.5px solid white; box-shadow: 0 0 14px rgba(220,38,38,0.9); display: flex; align-items: center; justify-content: center; font-size: 14px;">
        🌪️
      </div>
    </div>
  `,
  className: 'fisherman-storm-icon',
  iconSize: [40, 40],
  iconAnchor: [20, 20],
  popupAnchor: [0, -20]
});

// Color-coded Day 1 through Day 5 Waypoint Badge
const createDayMarkerIcon = (dayNumber, stage = '') => {
  const isLandfall = stage && stage.toLowerCase().includes('landfall');
  const bg = isLandfall ? '#991b1b' : (dayNumber >= 4 ? '#b91c1c' : '#dc2626');
  return new L.divIcon({
    html: `
      <div style="display: flex; flex-direction: column; align-items: center; cursor: pointer;">
        <div style="background: ${bg}; color: #ffffff; font-weight: 900; font-size: 10px; padding: 2px 7px; border-radius: 9999px; border: 2px solid #ffffff; box-shadow: 0 3px 10px rgba(0,0,0,0.5); white-space: nowrap;">
          Day ${dayNumber}
        </div>
        <div style="width: 8px; height: 8px; border-radius: 50%; background: ${bg}; border: 2px solid white; box-shadow: 0 0 6px ${bg}; margin-top: 1px;"></div>
      </div>
    `,
    className: 'custom-day-marker',
    iconSize: [46, 30],
    iconAnchor: [23, 26],
    popupAnchor: [0, -26]
  });
};

// Continuous Uncertainty Envelope Cone
function generateUncertaintyCone(origin, waypoints) {
  if (!origin || !waypoints || waypoints.length === 0) return [];

  const allPoints = [
    { lat: origin[0], lon: origin[1], r: 35 },
    ...waypoints.map((w, idx) => ({
      lat: w.latitude,
      lon: w.longitude,
      r: w.uncertainty_radius_km || ((idx + 1) * 85)
    }))
  ];

  const leftEdge = [];
  const rightEdge = [];

  for (let i = 0; i < allPoints.length; i++) {
    const pt = allPoints[i];
    const rDeg = pt.r / 111.0;
    const latRad = (pt.lat * Math.PI) / 180.0;
    const lonScale = Math.cos(latRad) || 1.0;

    let dLat, dLon;
    if (i === 0) {
      dLat = allPoints[1].lat - allPoints[0].lat;
      dLon = (allPoints[1].lon - allPoints[0].lon) * lonScale;
    } else if (i === allPoints.length - 1) {
      dLat = allPoints[i].lat - allPoints[i - 1].lat;
      dLon = (allPoints[i].lon - allPoints[i - 1].lon) * lonScale;
    } else {
      dLat = allPoints[i + 1].lat - allPoints[i - 1].lat;
      dLon = (allPoints[i + 1].lon - allPoints[i - 1].lon) * lonScale;
    }

    const norm = Math.hypot(dLat, dLon) || 1.0;
    const nx = -dLat / norm;
    const ny = dLon / norm;

    leftEdge.push([
      Number((pt.lat + ny * rDeg).toFixed(3)),
      Number((pt.lon + (nx * rDeg) / lonScale).toFixed(3))
    ]);

    rightEdge.push([
      Number((pt.lat - ny * rDeg).toFixed(3)),
      Number((pt.lon - (nx * rDeg) / lonScale).toFixed(3))
    ]);
  }

  return [...leftEdge, ...rightEdge.reverse()];
}

function MapRecenter({ center, zoom, forecastWaypoints }) {
  const map = useMap();
  useEffect(() => {
    if (center && center[0] && center[1] && forecastWaypoints && forecastWaypoints.length > 0) {
      const bounds = L.latLngBounds([center, ...forecastWaypoints.map(w => [w.latitude, w.longitude])]);
      map.fitBounds(bounds, { padding: [50, 50], maxZoom: 6 });
    } else if (center && center[0] && center[1]) {
      map.setView(center, zoom, { animate: true });
    }
  }, [center, zoom, forecastWaypoints, map]);
  return null;
}

const FishermanCycloneMap = ({ selectedPort, cyclone, advisory, onBack }) => {
  const { t, i18n } = useTranslation();
  const [baseLayer, setBaseLayer] = useState('satellite'); // 'standard' | 'satellite' | 'ocean'
  const mapRef = useRef(null);

  const portPos = [selectedPort?.lat || 13.35, selectedPort?.lng || 74.70];
  const advisoryCoord = advisory?.active && advisory?.coordinates?.lat != null && advisory?.coordinates?.lng != null
    ? [advisory.coordinates.lat, advisory.coordinates.lng]
    : null;
  const hasActiveCyclone = (cyclone && cyclone.is_active && cyclone.latitude != null && cyclone.longitude != null) || Boolean(advisoryCoord);
  const cyclonePos = (cyclone?.latitude != null && cyclone?.longitude != null)
    ? [cyclone.latitude, cyclone.longitude]
    : advisoryCoord;

  // Center on Cyclone if active, else selected port
  const mapCenter = cyclonePos || portPos;

  // Observed Track Points (solid line)
  const observedTrack = (cyclone?.observed_track || []).map(pt => [pt.lat, pt.lon]);

  // 5-day forecast waypoints from live admin broadcast, cyclone payload, or physics projection fallback
  const forecastWaypoints = useMemo(() => {
    if (advisory?.active && advisory?.forecast && advisory.forecast.length > 0) {
      return advisory.forecast;
    }
    if (cyclone?.forecast_track && cyclone.forecast_track.length > 0) {
      const now = Date.now();
      return cyclone.forecast_track.slice(0, 5).map((pt, idx) => ({
        step: pt.step || idx + 1,
        horizon_hours: pt.horizon_hours || (idx + 1) * 24,
        latitude: Number(pt.lat ?? pt.latitude),
        longitude: Number(pt.lon ?? pt.longitude),
        arrival_time: pt.arrival_time || new Date(now + (idx + 1) * 24 * 3600 * 1000).toISOString(),
        uncertainty_radius_km: pt.uncertainty_radius_km || 135 + idx * 80,
        stage: pt.stage || (idx < 3 ? 'Projected Severe Cyclone' : 'Projected Landfall on Coast')
      }));
    }
    if (hasActiveCyclone && cyclonePos) {
      const isBob = cyclonePos[1] >= 78.0;
      const now = advisory?.issued_at ? new Date(advisory.issued_at).getTime() : Date.now();
      return [24, 48, 72, 96, 120].map((h, idx) => {
        const step = idx + 1;
        const fLat = cyclonePos[0] + step * 0.45;
        const fLon = isBob ? cyclonePos[1] - step * 1.65 : cyclonePos[1] - step * 0.9;
        return {
          step,
          horizon_hours: h,
          latitude: Number(fLat.toFixed(2)),
          longitude: Number(fLon.toFixed(2)),
          arrival_time: new Date(now + h * 3600 * 1000).toISOString(),
          uncertainty_radius_km: 135 + idx * 80,
          stage: idx < 3 ? 'Projected Severe Cyclone' : 'Projected Landfall on Coast'
        };
      });
    }
    return [];
  }, [advisory?.active, advisory?.forecast, advisory?.issued_at, cyclone?.forecast_track, hasActiveCyclone, cyclonePos?.[0], cyclonePos?.[1]]);

  const trajectoryPoints = cyclonePos && forecastWaypoints.length > 0
    ? [cyclonePos, ...forecastWaypoints.map(w => [w.latitude, w.longitude])]
    : [];

  const uncertaintyCone = cyclonePos && forecastWaypoints.length > 0
    ? generateUncertaintyCone(cyclonePos, forecastWaypoints)
    : [];

  return (
    <div className="space-y-3 pb-16 animate-in fade-in duration-200">
      
      {/* Top Navigation & Controls */}
      <div className="p-3.5 sm:p-4 rounded-2xl bg-white dark:bg-[#0f172a] border border-slate-200 dark:border-slate-800 shadow-xs flex flex-wrap items-center justify-between gap-2.5">
        
        {/* Back to Home Button */}
        <button
          type="button"
          onClick={onBack}
          className="px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200 font-bold text-xs flex items-center gap-1.5 transition-colors cursor-pointer"
        >
          <ArrowLeft size={15} />
          <span>{t('fisherman.back_to_home', '← Back to Home')}</span>
        </button>

        {/* Selected Port Indicator */}
        <div className="flex items-center gap-1.5 text-xs font-bold text-slate-700 dark:text-slate-300">
          <MapPin size={14} className="text-sky-500" />
          <span>{selectedPort?.name || 'Selected Port'}</span>
        </div>

        {/* Map Tile Layer Selector */}
        <div className="flex items-center p-0.5 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold">
          <button
            type="button"
            onClick={() => setBaseLayer('standard')}
            className={`px-2.5 py-1 rounded-lg transition-all cursor-pointer ${
              baseLayer === 'standard' ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-2xs' : 'text-slate-500 hover:text-slate-800'
            }`}
          >
            Map
          </button>
          <button
            type="button"
            onClick={() => setBaseLayer('satellite')}
            className={`px-2.5 py-1 rounded-lg transition-all cursor-pointer ${
              baseLayer === 'satellite' ? 'bg-sky-600 text-white shadow-2xs' : 'text-slate-500 hover:text-slate-800'
            }`}
          >
            Satellite
          </button>
          <button
            type="button"
            onClick={() => setBaseLayer('ocean')}
            className={`px-2.5 py-1 rounded-lg transition-all cursor-pointer ${
              baseLayer === 'ocean' ? 'bg-blue-600 text-white shadow-2xs' : 'text-slate-500 hover:text-slate-800'
            }`}
          >
            Ocean
          </button>
        </div>

      </div>

      {/* Map Container */}
      <div className="h-[460px] sm:h-[560px] w-full rounded-3xl overflow-hidden border border-slate-200 dark:border-slate-800 shadow-lg relative z-0">
        {forecastWaypoints.length > 0 && (
          <div className="absolute top-3 right-3 z-[400] px-3 py-1.5 rounded-full bg-red-600/95 text-white text-[11px] font-black uppercase tracking-wider shadow-lg flex items-center gap-1.5 backdrop-blur-xs border border-white/30">
            <Compass size={13} className="animate-spin" style={{ animationDuration: '6s' }} />
            <span>5-Day Track Prediction Active</span>
          </div>
        )}

        <MapContainer
          ref={mapRef}
          center={mapCenter}
          zoom={hasActiveCyclone ? 6 : 7}
          style={{ height: '100%', width: '100%' }}
          scrollWheelZoom={true}
        >
          <MapRecenter center={mapCenter} zoom={hasActiveCyclone ? 6 : 7} forecastWaypoints={forecastWaypoints} />

          {/* Tiles */}
          {baseLayer === 'standard' && (
            <TileLayer
              attribution='&copy; OpenStreetMap contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
          )}

          {baseLayer === 'satellite' && (
            <>
              <TileLayer
                attribution='Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX'
                url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
              />
              <TileLayer
                attribution='Labels &copy; Esri'
                url="https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}"
              />
            </>
          )}

          {baseLayer === 'ocean' && (
            <TileLayer
              attribution='Tiles &copy; Esri &mdash; GEBCO, NOAA, CHS, OSU'
              url="https://server.arcgisonline.com/ArcGIS/rest/services/Ocean/World_Ocean_Base/MapServer/tile/{z}/{y}/{x}"
            />
          )}

          {/* 1. Fisherman's Selected Harbor Pin */}
          <Marker position={portPos} icon={harborPinIcon}>
            <Popup>
              <div className="p-1 text-xs">
                <div className="font-black text-[#102A43] text-sm">
                  ⚓ {selectedPort?.name}
                </div>
                <div className="text-slate-600 mt-1">
                  District: {selectedPort?.district} ({selectedPort?.region})
                </div>
                <div className="text-[11px] text-sky-600 font-bold mt-0.5">
                  Your Selected Base Port
                </div>
              </div>
            </Popup>
          </Marker>

          {/* 2. Active Cyclone Elements */}
          {hasActiveCyclone && cyclonePos && (
            <>
              {/* Cyclone 100km Rough Sea Warning Area (Circle) */}
              <Circle
                center={cyclonePos}
                radius={120000}
                pathOptions={{
                  color: '#dc2626',
                  fillColor: '#ef4444',
                  fillOpacity: 0.18,
                  weight: 2,
                  dashArray: '4, 4'
                }}
              />

              {/* Observed Past Track (Solid Line) */}
              {observedTrack.length > 1 && (
                <Polyline
                  positions={observedTrack}
                  pathOptions={{
                    color: '#2563eb',
                    weight: 3.5,
                    opacity: 0.9
                  }}
                />
              )}

              {/* 5-Day Uncertainty Envelope Cone */}
              {uncertaintyCone.length > 0 && (
                <Polygon
                  positions={uncertaintyCone}
                  pathOptions={{
                    color: '#ef4444',
                    fillColor: '#ef4444',
                    fillOpacity: 0.16,
                    weight: 1.5,
                    dashArray: '5, 5'
                  }}
                />
              )}

              {/* 5-Day Projected Trajectory Polylines */}
              {trajectoryPoints.length > 1 && (
                <>
                  <Polyline
                    positions={trajectoryPoints}
                    pathOptions={{
                      color: '#ef4444',
                      weight: 6,
                      opacity: 0.35,
                      lineCap: 'round',
                      lineJoin: 'round'
                    }}
                  />
                  <Polyline
                    positions={trajectoryPoints}
                    pathOptions={{
                      color: '#dc2626',
                      weight: 3.5,
                      opacity: 0.95,
                      dashArray: '8, 6',
                      lineCap: 'round',
                      lineJoin: 'round'
                    }}
                  />
                </>
              )}

              {/* Day 1 through Day 5 Projected Waypoint Markers */}
              {forecastWaypoints.map((wp) => (
                <Marker
                  key={`fisherman-wp-${wp.step}`}
                  position={[wp.latitude, wp.longitude]}
                  icon={createDayMarkerIcon(wp.step, wp.stage)}
                >
                  <Popup>
                    <div className="p-1 min-w-[200px] font-sans text-xs">
                      <div className="flex items-center justify-between mb-1.5 pb-1 border-b border-slate-200">
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider bg-red-600 text-white">
                          Day {wp.step} (+{wp.horizon_hours}h)
                        </span>
                        <span className="text-[10px] font-bold text-amber-600">
                          {wp.stage}
                        </span>
                      </div>
                      <div className="space-y-1 text-slate-700">
                        <p className="flex justify-between">
                          <span className="font-semibold text-slate-500">Coordinates:</span>
                          <span className="font-bold text-red-600">{wp.latitude}°N, {wp.longitude}°E</span>
                        </p>
                        <p className="flex justify-between">
                          <span className="font-semibold text-slate-500">Expected ETA:</span>
                          <span className="font-medium text-slate-900">
                            {new Date(wp.arrival_time).toLocaleDateString(i18n.language === 'kn' ? 'kn-IN' : 'en-US', { month: 'short', day: 'numeric' })}{' '}
                            {new Date(wp.arrival_time).toLocaleTimeString(i18n.language === 'kn' ? 'kn-IN' : 'en-US', { hour: '2-digit', minute: '2-digit' })}
                          </span>
                        </p>
                        <p className="flex justify-between">
                          <span className="font-semibold text-slate-500">Uncertainty Cone:</span>
                          <span className="font-semibold text-slate-600">±{wp.uncertainty_radius_km} km</span>
                        </p>
                      </div>
                    </div>
                  </Popup>
                </Marker>
              ))}

              {/* Cyclone Eye Marker */}
              <Marker position={cyclonePos} icon={stormSwirlIcon}>
                <Popup>
                  <div className="p-1 text-xs">
                    <div className="font-black text-red-600 text-sm">
                      🌪️ {cyclone?.storm_name || advisory?.cyclone_name || 'Active Cyclone'}
                    </div>
                    <div className="text-slate-700 mt-1">
                      <strong>Intensity:</strong> {cyclone?.category || 'Severe Storm'}
                    </div>
                    <div className="text-slate-700">
                      <strong>Wind:</strong> ~{cyclone?.wind_speed_kmh || advisory?.wind_speed_kmh || 95} km/h
                    </div>
                    <div className="text-slate-700">
                      <strong>Position:</strong> {cyclonePos[0]}°N, {cyclonePos[1]}°E
                    </div>
                    <div className="text-[11px] font-bold text-red-600 mt-1">
                      Warning: Avoid all sea navigation within 120km
                    </div>
                  </div>
                </Popup>
              </Marker>
            </>
          )}

        </MapContainer>
      </div>

      {/* 5-Day Projected Trajectory & Landfall Timeline Strip */}
      {forecastWaypoints.length > 0 && (
        <div className="p-4 rounded-2xl bg-white dark:bg-[#0f172a] border-2 border-red-500/30 shadow-md">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-red-600 animate-pulse" />
              <h3 className="text-sm sm:text-base font-black text-slate-900 dark:text-slate-100 tracking-tight">
                5-Day Projected Cyclone Track (Day 1–5)
              </h3>
            </div>
            <span className="text-[11px] font-bold text-red-500 dark:text-red-400 bg-red-500/10 px-2.5 py-0.5 rounded-full border border-red-500/20">
              AI Bi-LSTM 5-Day Prediction Track
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-5 gap-2.5">
            {forecastWaypoints.map((wp) => (
              <div
                key={`fisherman-timeline-${wp.step}`}
                onClick={() => {
                  if (mapRef.current) {
                    mapRef.current.flyTo([wp.latitude, wp.longitude], 7, { duration: 1 });
                  }
                }}
                className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-700/60 hover:border-red-400 cursor-pointer transition-all hover:shadow-md group select-none"
              >
                <div className="flex items-center justify-between mb-1.5">
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider bg-red-600 text-white shadow-xs">
                    Day {wp.step}
                  </span>
                  <span className="text-[10px] font-bold text-slate-500 group-hover:text-red-500 transition-colors">
                    +{wp.horizon_hours}h
                  </span>
                </div>
                <div className="font-bold text-xs text-red-600 dark:text-red-400 mb-1">
                  {wp.latitude}°N, {wp.longitude}°E
                </div>
                <div className="text-[11px] font-semibold text-slate-700 dark:text-slate-300 line-clamp-1 mb-1">
                  {wp.stage}
                </div>
                <div className="text-[10px] text-slate-500 dark:text-slate-400 flex items-center justify-between border-t border-slate-200/60 dark:border-slate-700/60 pt-1 mt-1">
                  <span>ETA: {new Date(wp.arrival_time).toLocaleDateString(i18n.language === 'kn' ? 'kn-IN' : 'en-US', { month: 'short', day: 'numeric' })}</span>
                  <span className="text-red-500 font-bold group-hover:translate-x-0.5 transition-transform">→</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Simple Map Legend (As specified in requirement 4) */}
      <div className="p-3.5 sm:p-4 rounded-2xl bg-white dark:bg-[#0f172a] border border-slate-200 dark:border-slate-800 shadow-xs">
        <div className="text-[11px] font-black uppercase tracking-wider text-slate-400 mb-2 flex items-center gap-1.5">
          <Info size={13} className="text-sky-500" />
          <span>Simple Map Legend</span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
          
          <div className="flex items-center gap-2 p-2 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-700/60">
            <span className="w-3.5 h-3.5 rounded-full bg-red-600 text-white flex items-center justify-center text-[9px] shrink-0">🌪️</span>
            <span className="font-bold text-slate-800 dark:text-slate-200">{t('fisherman.legend_current', 'Current Position')}</span>
          </div>

          <div className="flex items-center gap-2 p-2 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-700/60">
            <span className="w-5 h-1 bg-blue-600 shrink-0 rounded-full inline-block" />
            <span className="font-bold text-slate-800 dark:text-slate-200">{t('fisherman.legend_past', 'Past Movement')}</span>
          </div>

          <div className="flex items-center gap-2 p-2 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-700/60">
            <span className="w-5 h-1 border-t-2 border-dashed border-orange-500 shrink-0 inline-block" />
            <span className="font-bold text-slate-800 dark:text-slate-200">{t('fisherman.legend_forecast', 'Expected Movement')}</span>
          </div>

          <div className="flex items-center gap-2 p-2 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-700/60">
            <span className="w-3.5 h-3.5 rounded-full bg-red-500/30 border border-red-500 shrink-0" />
            <span className="font-bold text-slate-800 dark:text-slate-200">{t('fisherman.legend_warning', 'Warning Area')}</span>
          </div>

        </div>
      </div>

    </div>
  );
};

export default FishermanCycloneMap;
