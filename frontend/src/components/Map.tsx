import { useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMapEvents } from 'react-leaflet';
import L from 'leaflet';

interface MapProps {
  onLocationSelect: (lat: number, lng: number) => void;
}

interface MarkerPosition {
  lat: number;
  lng: number;
}

interface HoverCoords {
  lat: number;
  lng: number;
}

// Component to handle map events (click and mousemove)
function MapEventHandler({ 
  onLocationSelect, 
  setMarker, 
  setHoverCoords 
}: { 
  onLocationSelect: (lat: number, lng: number) => void;
  setMarker: (pos: MarkerPosition | null) => void;
  setHoverCoords: (coords: HoverCoords | null) => void;
}) {
  useMapEvents({
    click(e) {
      const { lat, lng } = e.latlng;
      setMarker({ lat, lng });
      onLocationSelect(lat, lng);
    },
    mousemove(e) {
      const { lat, lng } = e.latlng;
      setHoverCoords({ lat, lng });
    },
    mouseout() {
      setHoverCoords(null);
    }
  });

  return null;
}

export default function Map({ onLocationSelect }: MapProps) {
  const [marker, setMarker] = useState<MarkerPosition | null>(null);
  const [hoverCoords, setHoverCoords] = useState<HoverCoords | null>(null);

  return (
    <div className="h-full w-full relative">
      <MapContainer
        center={[28, 10]}
        zoom={5}
        className="h-full w-full"
        scrollWheelZoom={true}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <MapEventHandler
          onLocationSelect={onLocationSelect}
          setMarker={setMarker}
          setHoverCoords={setHoverCoords}
        />

        {marker && (
          <Marker position={[marker.lat, marker.lng]}>
            <Popup>
              <div className="text-center py-1">
                <h3 className="font-semibold text-sm text-gray-800 mb-1">Selected Location</h3>
                <p className="text-xs text-gray-600">
                  Lat: {marker.lat.toFixed(4)}
                  <br />
                  Lng: {marker.lng.toFixed(4)}
                </p>
              </div>
            </Popup>
          </Marker>
        )}
      </MapContainer>

      {/* Instruction overlay when no marker */}
      {!marker && (
        <div className="absolute top-4 left-1/2 transform -translate-x-1/2 bg-white rounded-lg shadow-md px-4 py-3 z-[1000] pointer-events-none border border-gray-200">
          <p className="text-sm text-gray-700 font-medium">
            Click anywhere on the map to select a location
          </p>
        </div>
      )}

      {/* Hover coordinates badge */}
      {hoverCoords && (
        <div className="absolute bottom-4 left-4 bg-slate-800 text-white rounded-md shadow-lg px-3 py-2 z-[1000] pointer-events-none">
          <p className="text-xs font-mono">
            {hoverCoords.lat.toFixed(4)}, {hoverCoords.lng.toFixed(4)}
          </p>
        </div>
      )}
    </div>
  );
}