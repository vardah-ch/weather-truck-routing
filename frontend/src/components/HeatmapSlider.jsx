import React, { useState, useEffect } from 'react'
import { MapContainer, TileLayer, GeoJSON } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet.heat'
import './HeatmapSlider.css'

function HeatmapSlider({ routes, heatmapData, departure }) {
  const [currentHour, setCurrentHour] = useState(0)
  const [map, setMap] = useState(null)
  const [heatLayer, setHeatLayer] = useState(null)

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

  useEffect(() => {
    if (!map || !heatmapData.grids[currentHour]) return

    if (heatLayer) {
      map.removeLayer(heatLayer)
    }

    const grid = heatmapData.grids[currentHour]
    const heatData = grid.map(([lat, lon, intensity]) => [lat, lon, intensity])

    const newHeatLayer = L.heatLayer(heatData, {
      radius: 50,
      blur: 25,
      maxZoom: 1,
      gradient: { 0.0: 'blue', 0.5: 'yellow', 0.75: 'orange', 1.0: 'red' },
    }).addTo(map)

    setHeatLayer(newHeatLayer)
  }, [map, currentHour, heatmapData, heatLayer])

  const currentTime = new Date(heatmapData.hours[currentHour])

  return (
    <div className="heatmap-container">
      <div className="heatmap-controls">
        <div className="time-info">
          <strong>Hour:</strong> {currentHour} - {currentTime.toLocaleString()}
        </div>
        <input
          type="range"
          min="0"
          max={heatmapData.hours.length - 1}
          value={currentHour}
          onChange={(e) => setCurrentHour(parseInt(e.target.value))}
          className="hour-slider"
        />
        <div className="hour-labels">
          <span>0h</span>
          <span>24h</span>
          <span>48h</span>
        </div>
      </div>

      <MapContainer
        bounds={boundsArray}
        style={{ width: '100%', height: 'calc(100% - 100px)' }}
        boundsOptions={{ padding: [50, 50] }}
        whenCreated={setMap}
      >
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; OpenStreetMap contributors'
        />
        {routes.map((route) => (
          route.geometry && (
            <GeoJSON
              key={route.id}
              data={route.geometry}
              style={() => ({ color: '#333', weight: 2, opacity: 0.5 })}
            />
          )
        ))}
      </MapContainer>
    </div>
  )
}

export default HeatmapSlider
