import React, { useState } from 'react';
import { MapPin, Navigation } from 'lucide-react';

export interface PresetLocation {
  name: string;
  lat: number;
  lng: number;
  zone: string;
}

export const PRESET_LOCATIONS: PresetLocation[] = [
  { name: 'College Library', lat: 37.4275, lng: -122.1697, zone: 'Academic Core' },
  { name: 'College Library Entrance', lat: 37.4277, lng: -122.1695, zone: 'Academic Core' },
  { name: 'Student Union Cafe', lat: 37.4242, lng: -122.1705, zone: 'Central Plaza' },
  { name: 'Engineering Hall', lat: 37.4285, lng: -122.1730, zone: 'West Campus' },
  { name: 'Metro Transit Station', lat: 37.4310, lng: -122.1650, zone: 'Transit Hub' },
  { name: 'Sports Complex Gym', lat: 37.4335, lng: -122.1610, zone: 'North Athletics' },
  { name: 'Central Shopping Mall', lat: 37.4215, lng: -122.1635, zone: 'Downtown' },
];

interface LocationMapPickerProps {
  location: string;
  latitude?: number;
  longitude?: number;
  onChange: (loc: string, lat: number, lng: number) => void;
  readOnly?: boolean;
  comparePoint?: { name: string; lat?: number; lng?: number };
}

export const LocationMapPicker: React.FC<LocationMapPickerProps> = ({
  location,
  latitude = 37.4275,
  longitude = -122.1697,
  onChange,
  readOnly = false,
  comparePoint,
}) => {
  const [mapView, setMapView] = useState<'radar' | 'osm'>('radar');

  // Map lat/lng around campus center (37.420..37.436, -122.176..-122.158) to 0..100%
  const toPercent = (lat: number, lng: number) => {
    const x = ((lng - -122.176) / (-122.158 - -122.176)) * 100;
    const y = (1 - (lat - 37.420) / (37.436 - 37.420)) * 100;
    return {
      x: Math.max(8, Math.min(92, x)),
      y: Math.max(10, Math.min(90, y)),
    };
  };

  const activePos = toPercent(latitude, longitude);
  const comparePos =
    comparePoint?.lat !== undefined && comparePoint?.lng !== undefined
      ? toPercent(comparePoint.lat, comparePoint.lng)
      : null;

  return (
    <div className="rounded-xl border border-violet-500/25 bg-navy-950/80 overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2 border-b border-white/10 bg-navy-900/70">
        <div className="flex items-center gap-2 text-xs font-medium text-slate-300">
          <Navigation className="w-3.5 h-3.5 text-electric-400" />
          <span>Geolocation Radar & Map</span>
        </div>
        <div className="flex gap-1 text-[11px]">
          <button
            type="button"
            onClick={() => setMapView('radar')}
            className={`px-2 py-0.5 rounded ${
              mapView === 'radar' ? 'bg-electric-500/30 text-electric-400' : 'text-slate-400 hover:text-white'
            }`}
          >
            AI Geo Radar
          </button>
          <button
            type="button"
            onClick={() => setMapView('osm')}
            className={`px-2 py-0.5 rounded ${
              mapView === 'osm' ? 'bg-electric-500/30 text-electric-400' : 'text-slate-400 hover:text-white'
            }`}
          >
            OpenStreetMap
          </button>
        </div>
      </div>

      {mapView === 'radar' ? (
        <div className="relative h-56 w-full bg-[#060b1e] overflow-hidden select-none">
          {/* Grid & radar rings */}
          <svg className="absolute inset-0 w-full h-full opacity-35" viewBox="0 0 400 220">
            <defs>
              <pattern id="grid" width="25" height="25" patternUnits="userSpaceOnUse">
                <path d="M 25 0 L 0 0 0 25" fill="none" stroke="rgba(56,189,248,0.18)" strokeWidth="0.7" />
              </pattern>
            </defs>
            <rect width="400" height="220" fill="url(#grid)" />
            <circle cx="200" cy="110" r="45" fill="none" stroke="rgba(139,92,246,0.35)" strokeDasharray="4 4" />
            <circle cx="200" cy="110" r="85" fill="none" stroke="rgba(56,189,248,0.25)" strokeDasharray="4 4" />
            {comparePos && (
              <line
                x1={(activePos.x / 100) * 400}
                y1={(activePos.y / 100) * 220}
                x2={(comparePos.x / 100) * 400}
                y2={(comparePos.y / 100) * 220}
                stroke="#38bdf8"
                strokeWidth="2"
                strokeDasharray="5 4"
              />
            )}
          </svg>

          {/* Preset campus/city landmarks */}
          {PRESET_LOCATIONS.map((p) => {
            const pos = toPercent(p.lat, p.lng);
            const isSelected = location.toLowerCase() === p.name.toLowerCase();
            return (
              <button
                key={p.name}
                type="button"
                disabled={readOnly}
                onClick={() => onChange(p.name, p.lat, p.lng)}
                style={{ left: `${pos.x}%`, top: `${pos.y}%` }}
                className={`absolute -translate-x-1/2 -translate-y-1/2 group flex flex-col items-center ${
                  readOnly ? 'cursor-default' : 'cursor-pointer'
                }`}
                title={`${p.name} (${p.zone})`}
              >
                <span
                  className={`w-2.5 h-2.5 rounded-full transition-all ${
                    isSelected
                      ? 'bg-electric-400 ring-4 ring-electric-400/30 scale-125'
                      : 'bg-slate-400/60 group-hover:bg-violet-400'
                  }`}
                />
                <span className="mt-0.5 text-[9px] whitespace-nowrap px-1.5 py-0.5 rounded bg-navy-950/85 text-slate-300 border border-white/10">
                  {p.name}
                </span>
              </button>
            );
          })}

          {/* Active selected coordinate marker */}
          <div
            style={{ left: `${activePos.x}%`, top: `${activePos.y}%` }}
            className="absolute -translate-x-1/2 -translate-y-full pointer-events-none"
          >
            <MapPin className="w-5 h-5 text-sky-400 drop-shadow-[0_0_8px_rgba(56,189,248,0.8)]" />
          </div>

          {comparePos && (
            <div
              style={{ left: `${comparePos.x}%`, top: `${comparePos.y}%` }}
              className="absolute -translate-x-1/2 -translate-y-full pointer-events-none"
            >
              <MapPin className="w-5 h-5 text-violet-400 drop-shadow-[0_0_8px_rgba(167,139,250,0.8)]" />
            </div>
          )}
        </div>
      ) : (
        <div className="h-56 w-full bg-navy-950">
          <iframe
            title="OpenStreetMap Location"
            className="w-full h-full border-0 opacity-90"
            src={`https://www.openstreetmap.org/export/embed.html?bbox=${longitude - 0.008},${latitude - 0.006},${
              longitude + 0.008
            },${latitude + 0.006}&layer=mapnik&marker=${latitude},${longitude}`}
          />
        </div>
      )}

      <div className="px-3 py-2 text-[11px] text-slate-400 flex flex-wrap items-center justify-between gap-2 bg-navy-900/50">
        <span>
          Selected: <strong className="text-slate-200">{location || 'Pin a location'}</strong>
        </span>
        <span className="font-mono text-slate-400">
          {latitude.toFixed(4)}, {longitude.toFixed(4)} (Privacy-fuzzed radius)
        </span>
      </div>
    </div>
  );
};
