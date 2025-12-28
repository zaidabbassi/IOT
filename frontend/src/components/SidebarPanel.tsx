import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart } from 'recharts';

interface SidebarPanelProps {
  selectedLocation: { lat: number; lng: number } | null;
  forecastData: any | null;
  loading: boolean;
  error: string | null;
  onEstimate: () => void;
}

// Helper function to get potential rating
function getPotentialRating(annualKwh: number): { label: string; bgColor: string; textColor: string; borderColor: string } {
  if (annualKwh > 2300) {
    return { 
      label: 'Exceptional', 
      bgColor: 'bg-emerald-50', 
      textColor: 'text-emerald-800',
      borderColor: 'border-emerald-300'
    };
  } else if (annualKwh >= 2000) {
    return { 
      label: 'Very Good', 
      bgColor: 'bg-green-50', 
      textColor: 'text-green-800',
      borderColor: 'border-green-300'
    };
  } else if (annualKwh >= 1700) {
    return { 
      label: 'Good', 
      bgColor: 'bg-yellow-50', 
      textColor: 'text-yellow-800',
      borderColor: 'border-yellow-300'
    };
  } else if (annualKwh >= 1400) {
    return { 
      label: 'Moderate', 
      bgColor: 'bg-orange-50', 
      textColor: 'text-orange-800',
      borderColor: 'border-orange-300'
    };
  } else {
    return { 
      label: 'Low', 
      bgColor: 'bg-red-50', 
      textColor: 'text-red-800',
      borderColor: 'border-red-300'
    };
  }
}

export default function SidebarPanel({
  selectedLocation,
  forecastData,
  loading,
  error,
  onEstimate
}: SidebarPanelProps) {
  return (
    <div className="h-full bg-white flex flex-col">
      {/* Header */}
      <div className="px-5 py-4 border-b border-gray-200 bg-slate-50 flex-shrink-0">
        <h2 className="text-base font-semibold text-gray-900">Solar Analysis</h2>
        <p className="text-xs text-gray-500 mt-1">Production estimation and forecast</p>
      </div>

      {/* Content - Scrollable */}
      <div className="flex-1 overflow-y-auto px-5 py-4">
        {/* Loading State */}
        {loading && (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <div className="inline-block animate-spin rounded-full h-12 w-12 border-4 border-gray-200 border-t-slate-800 mb-4"></div>
              <h3 className="text-sm font-medium text-gray-900 mb-1">Processing Data</h3>
              <p className="text-xs text-gray-500">Analyzing solar forecast...</p>
            </div>
          </div>
        )}

        {/* Error State */}
        {error && !loading && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <div className="flex items-start">
              <svg className="w-5 h-5 text-red-600 mt-0.5 mr-3 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
              </svg>
              <div>
                <h3 className="text-sm font-semibold text-red-800 mb-1">Error</h3>
                <p className="text-xs text-red-700">{error}</p>
              </div>
            </div>
            <button
              onClick={onEstimate}
              className="mt-3 w-full bg-red-600 hover:bg-red-700 text-white text-sm font-medium py-2 px-4 rounded-md transition-colors duration-200"
            >
              Retry
            </button>
          </div>
        )}

        {/* No Selection State */}
        {!selectedLocation && !loading && !error && (
          <div className="flex items-center justify-center h-full">
            <div className="text-center px-4">
              <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
              </div>
              <h3 className="text-sm font-medium text-gray-900 mb-1">No Location Selected</h3>
              <p className="text-xs text-gray-500">Click on the map to estimate solar potential</p>
            </div>
          </div>
        )}

        {/* Selected Location - Show estimate button */}
        {selectedLocation && !loading && !error && !forecastData && (
          <div>
            <div className="bg-slate-50 rounded-lg p-4 mb-4">
              <h3 className="text-sm font-semibold text-gray-700 mb-3">Selected Location</h3>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">Latitude:</span>
                  <span className="font-mono text-gray-900">{selectedLocation.lat.toFixed(4)}°</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">Longitude:</span>
                  <span className="font-mono text-gray-900">{selectedLocation.lng.toFixed(4)}°</span>
                </div>
              </div>
            </div>

            <button
              onClick={onEstimate}
              disabled={!selectedLocation}
              className="w-full bg-slate-800 hover:bg-slate-700 text-white font-medium py-3 px-4 rounded-lg transition-colors duration-200 shadow-sm disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Generate Solar Forecast
            </button>

            <p className="text-xs text-gray-500 mt-3 text-center">
              Click to analyze solar potential for this location
            </p>
          </div>
        )}

        {/* Forecast Data Display */}
        {forecastData && !loading && !error && (
          <div className="space-y-4">
            {/* Location Info */}
            <div className="bg-slate-50 rounded-lg p-4">
              <h3 className="text-sm font-semibold text-gray-700 mb-3">Analyzed Location</h3>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600">Latitude:</span>
                  <span className="font-mono text-gray-900">{forecastData.location?.latitude?.toFixed(4)}°</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Longitude:</span>
                  <span className="font-mono text-gray-900">{forecastData.location?.longitude?.toFixed(4)}°</span>
                </div>
              </div>
            </div>

            {/* Annual Production Estimate */}
            {forecastData.estimated_annual_kwh && (
              <>
                <div className="bg-amber-50 border-2 border-amber-400 rounded-lg p-5 shadow-sm">
                  <h3 className="text-xs font-semibold text-gray-700 mb-3 uppercase tracking-wide">Annual Production Estimate</h3>
                  <div className="flex items-baseline justify-center mb-2">
                    <span className="text-4xl font-bold text-amber-700">
                      {forecastData.estimated_annual_kwh.toFixed(0)}
                    </span>
                  </div>
                  <p className="text-center text-sm font-medium text-gray-700">
                    kWh/year per kW installed
                  </p>
                </div>

                {/* Potential Rating */}
                {(() => {
                  const rating = getPotentialRating(forecastData.estimated_annual_kwh);
                  return (
                    <div className={`${rating.bgColor} border ${rating.borderColor} rounded-lg p-4`}>
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-xs font-medium text-gray-600 mb-1">Solar Potential</p>
                          <p className={`text-lg font-bold ${rating.textColor}`}>
                            {rating.label}
                          </p>
                        </div>
                        <div className={`text-right ${rating.textColor}`}>
                          <p className="text-sm font-semibold">
                            {forecastData.estimated_annual_kwh.toFixed(0)} kWh
                          </p>
                          <p className="text-xs">per year</p>
                        </div>
                      </div>
                    </div>
                  );
                })()}
              </>
            )}

            {/* Chart - Daily Predictions */}
            {forecastData.daily_predictions && forecastData.daily_predictions.length > 0 && (
              <div className="bg-white border border-gray-200 rounded-lg p-4">
                <h3 className="text-sm font-semibold text-gray-900 mb-2">Daily Forecast</h3>
                <p className="text-xs text-gray-500 mb-4">
                  {forecastData.forecast_days} days analyzed
                </p>
                
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart
                      data={forecastData.daily_predictions.map((day: any) => ({
                        date: new Date(day.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
                        lower: day.hybrid_predictions?.lower || 0,
                        mid: day.hybrid_predictions?.mid || 0,
                        upper: day.hybrid_predictions?.upper || 0,
                      }))}
                      margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                      <XAxis 
                        dataKey="date" 
                        tick={{ fontSize: 11 }}
                        stroke="#6b7280"
                      />
                      <YAxis 
                        tick={{ fontSize: 11 }}
                        stroke="#6b7280"
                        label={{ value: 'kWh/day', angle: -90, position: 'insideLeft', style: { fontSize: 11, fill: '#6b7280' } }}
                      />
                      <Tooltip 
                        contentStyle={{ 
                          backgroundColor: 'rgba(255, 255, 255, 0.95)', 
                          border: '1px solid #e5e7eb',
                          borderRadius: '8px',
                          fontSize: '12px'
                        }}
                        formatter={(value: any) => [`${Number(value).toFixed(2)} kWh`, '']}
                        labelStyle={{ fontWeight: 'bold', color: '#374151' }}
                      />
                      <defs>
                        <linearGradient id="colorRange" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#fbbf24" stopOpacity={0.3}/>
                          <stop offset="95%" stopColor="#fbbf24" stopOpacity={0.05}/>
                        </linearGradient>
                      </defs>
                      <Area 
                        type="monotone" 
                        dataKey="upper" 
                        stroke="none"
                        fill="url(#colorRange)"
                        fillOpacity={1}
                      />
                      <Area 
                        type="monotone" 
                        dataKey="lower" 
                        stroke="none"
                        fill="#ffffff"
                        fillOpacity={1}
                      />
                      <Line 
                        type="monotone" 
                        dataKey="mid" 
                        stroke="#f97316" 
                        strokeWidth={3}
                        dot={{ fill: '#f97316', r: 4 }}
                        activeDot={{ r: 6 }}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>

                <div className="mt-4 flex items-center justify-center space-x-4 text-xs">
                  <div className="flex items-center">
                    <div className="w-3 h-3 bg-orange-500 rounded-full mr-1"></div>
                    <span className="text-gray-600">Median (P50)</span>
                  </div>
                  <div className="flex items-center">
                    <div className="w-3 h-3 bg-yellow-300 rounded-full mr-1"></div>
                    <span className="text-gray-600">Range P15-P85</span>
                  </div>
                </div>
              </div>
            )}

            {/* Important Note */}
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div className="flex items-start">
                <svg className="h-5 w-5 text-blue-600 mt-0.5 mr-2 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                </svg>
                <div>
                  <h4 className="text-sm font-semibold text-blue-900 mb-1">Important Note</h4>
                  <p className="text-xs text-blue-800 leading-relaxed">
                    Current period shows winter production. Annual potential is based on typical meteorological year data.
                  </p>
                </div>
              </div>
            </div>

            {/* Detailed Daily Predictions Table */}
            <div className="bg-white border border-gray-200 rounded-lg p-4">
              <h3 className="text-sm font-semibold text-gray-900 mb-3">Daily Details</h3>
              
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {forecastData.daily_predictions?.map((day: any, index: number) => (
                  <div key={index} className="bg-gray-50 rounded p-3 text-sm hover:bg-gray-100 transition-colors">
                    <div className="flex justify-between items-center mb-2">
                      <span className="font-semibold text-gray-700">
                        {new Date(day.date).toLocaleDateString('en-US', { 
                          weekday: 'short', 
                          month: 'short', 
                          day: 'numeric' 
                        })}
                      </span>
                      <span className="text-xs text-gray-500">{day.hours_in_day}h</span>
                    </div>
                    
                    {day.hybrid_predictions && (
                      <div className="space-y-1 text-xs">
                        <div className="flex justify-between">
                          <span className="text-gray-600">Min (P15):</span>
                          <span className="font-mono text-orange-600">{day.hybrid_predictions.lower?.toFixed(2)} kWh</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-600">Avg (P50):</span>
                          <span className="font-mono font-semibold text-green-600">{day.hybrid_predictions.mid?.toFixed(2)} kWh</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-600">Max (P85):</span>
                          <span className="font-mono text-blue-600">{day.hybrid_predictions.upper?.toFixed(2)} kWh</span>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* New Estimate Button */}
            <button
              onClick={onEstimate}
              className="w-full bg-slate-100 hover:bg-slate-200 text-slate-800 font-medium py-2.5 px-4 rounded-lg transition-colors duration-200 text-sm"
            >
              New Analysis
            </button>
          </div>
        )}
      </div>
    </div>
  );
}