import { useState } from 'react';
import axios from 'axios';
import 'leaflet/dist/leaflet.css';

// Fix for default marker icon in React-Leaflet
import L from 'leaflet';
import icon from 'leaflet/dist/images/marker-icon.png';
import iconShadow from 'leaflet/dist/images/marker-shadow.png';

import Map from './components/Map';
import SidebarPanel from './components/SidebarPanel';

let DefaultIcon = L.icon({
  iconUrl: icon,
  shadowUrl: iconShadow,
  iconSize: [25, 41],
  iconAnchor: [12, 41]
});

L.Marker.prototype.options.icon = DefaultIcon;

function App() {
  const [selectedLocation, setSelectedLocation] = useState<{ lat: number; lng: number } | null>(null);
  const [forecastData, setForecastData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLocationSelect = (lat: number, lng: number) => {
    console.log('Location selected:', { lat, lng });
    setSelectedLocation({ lat, lng });
    setForecastData(null);
    setError(null);
  };

  const handleEstimate = async () => {
    if (!selectedLocation) return;

    setLoading(true);
    setError(null);

    try {
      console.log('Fetching forecast for:', selectedLocation);
      
      // Call the actual FastAPI backend
      const response = await axios.post('http://localhost:8000/api/v1/forecast', {
        latitude: selectedLocation.lat,
        longitude: selectedLocation.lng,
        hours: 144
      }, {
        headers: {
          'Content-Type': 'application/json'
        },
        timeout: 60000 // 60 second timeout
      });

      console.log('Forecast response:', response.data);
      setForecastData(response.data);
    } catch (err) {
      console.error('Forecast error:', err);
      
      if (axios.isAxiosError(err)) {
        if (err.response) {
          // Server responded with error status
          setError(`Erreur serveur (${err.response.status}): ${err.response.data?.detail || err.message}`);
        } else if (err.request) {
          // Request made but no response
          setError('Impossible de joindre le serveur. Assurez-vous que le backend est lancé sur http://localhost:8000');
        } else {
          // Error setting up request
          setError(`Erreur de configuration: ${err.message}`);
        }
      } else {
        setError(err instanceof Error ? err.message : 'Erreur inconnue lors de la récupération des données');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="h-screen w-screen flex flex-col overflow-hidden">
      {/* Header */}
      <header className="bg-slate-800 text-white shadow-md flex-shrink-0">
        <div className="px-6 py-3">
          <h1 className="text-xl font-semibold">Solar Forecast Platform - North Africa</h1>
        </div>
      </header>

      {/* Main Content - Map + Sidebar */}
      <div className="flex-1 flex overflow-hidden">
        {/* Map Container - Takes remaining space */}
        <div className="flex-1 relative">
          <Map onLocationSelect={handleLocationSelect} />
        </div>
        
        {/* Sidebar Panel - Fixed width, always visible */}
        <div className="w-96 flex-shrink-0 border-l border-gray-300">
          <SidebarPanel
            selectedLocation={selectedLocation}
            forecastData={forecastData}
            loading={loading}
            error={error}
            onEstimate={handleEstimate}
          />
        </div>
      </div>
    </div>
  );
}

export default App;