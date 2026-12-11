import React from 'react'
import { MapContainer, TileLayer, GeoJSON, Popup, Marker } from 'react-leaflet'
import L from 'leaflet'
import './MapView.css'

const riskColors = {
  'Low': '#4caf50',
  'Moderate': '#ff9800',
  'High': '#ff5722',
  'Severe': '#f44336',
  'No Travel': '#9c27b0',
}

const riskOrder = { 'Low': 0, 'Moderate': 1, 'High': 2, 'Severe': 3, 'No Travel': 4 }

function MapView({ routes, recommendedId }) {
  if (!routes || routes.length === 0) return <div className="map-placeholder">No routes to display</div>

  const bounds = routes.reduce((b, route) => {
    if (!route.geometry) return b
    const coords = route.geometry.coordinates
    coords.forEach(([lon, lat]) => {
      b.minLat = Math.min(b.minLat, lat)
      b.maxLat = Math.max(b.maxLat, lat)
      b.minLon = Math.min(b.minLon, lon)
      b.maxLon = Math.max(b.maxLon, lon)
    })
    return b
  }, { minLat: Infinity, maxLat: -Infinity, minLon: Infinity, maxLon: -Infinity })

  const boundsArray = [[bounds.minLat, bounds.minLon], [bounds.maxLat, bounds.maxLon]]

  return (
    <div className="map-view">
      <MapContainer
        bounds={boundsArray}
        style={{ width: '100%', height: '100%' }}
        boundsOptions={{ padding: [50, 50] }}
      >
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; OpenStreetMap contributors'
        />

        {routes.map((route) => (
          <div key={route.id}>
            {route.geometry && (
              <GeoJSON
                data={route.geometry}
                style={() => ({
                  color: route.id === recommendedId ? '#2196f3' : '#999',
                  weight: route.id === recommendedId ? 4 : 2,
                  opacity: route.id === recommendedId ? 1 : 0.6,
                })}
              />
            )}

            {route.checkpoints && route.checkpoints.map((cp, idx) => (
              <Marker
                key={`${route.id}-${idx}`}
                position={[cp.lat, cp.lon]}
                icon={L.circleMarker([cp.lat, cp.lon], {
                  radius: 5,
                  fillColor: riskColors[cp.level] || '#999',
                  color: '#fff',
                  weight: 2,
                  opacity: 1,
                  fillOpacity: 0.8,
                }).setIcon(L.icon({
                  iconUrl: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAiIGhlaWdodD0iMjAiIHZpZXdCb3g9IjAgMCAyMCAyMCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48Y2lyY2xlIGN4PSIxMCIgY3k9IjEwIiByPSI4IiBmaWxsPSJjdXJyZW50Q29sb3IiLz48L3N2Zz4=',
                  iconSize: [20, 20],
                  iconAnchor: [10, 10],
                }))}
              >
                <Popup>
                  <div className="checkpoint-popup">
                    <strong>{cp.level}</strong><br />
                    <small>ETA: {new Date(cp.eta).toLocaleString()}</small><br />
                    <small>Wind: {cp.wind_mph} mph</small><br />
                    <small>Rain: {cp.rain_in_hr} in/hr</small><br />
                    <small>Snow: {cp.snowfall_in_hr} in/hr</small>
                  </div>
                </Popup>
              </Marker>
            ))}
          </div>
        ))}
      </MapContainer>
    </div>
  )
}

export default MapView
