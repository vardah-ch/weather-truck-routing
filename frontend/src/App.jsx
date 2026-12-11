import React, { useState, useEffect } from 'react'
import RouteForm from './components/RouteForm'
import MapView from './components/MapView'
import RouteList from './components/RouteList'
import HeatmapSlider from './components/HeatmapSlider'
import Legend from './components/Legend'
import { planRoute, getHeatmap } from './api'
import './App.css'

function App() {
  const [planData, setPlanData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [heatmapData, setHeatmapData] = useState(null)
  const [activeTab, setActiveTab] = useState('map')

  const handlePlan = async (origin, destination, departure, loadLbs) => {
    setLoading(true)
    setError(null)
    try {
      const data = await planRoute(origin, destination, departure, loadLbs)
      setPlanData(data)
      setHeatmapData(null)

      const heatmap = await getHeatmap(data.routes, data.departure)
      setHeatmapData(heatmap)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>Weather-Aware Truck Routing</h1>
      </header>

      <div className="app-container">
        <aside className="sidebar">
          <RouteForm onPlan={handlePlan} loading={loading} />
          {error && <div className="error-banner">{error}</div>}
          {planData && (
            <>
              <RouteList
                routes={planData.routes}
                recommendedId={planData.recommended_id}
                recommendation={planData.recommendation}
              />
            </>
          )}
        </aside>

        <main className="main-content">
          <div className="tabs">
            <button
              className={`tab-button ${activeTab === 'map' ? 'active' : ''}`}
              onClick={() => setActiveTab('map')}
            >
              Map
            </button>
            <button
              className={`tab-button ${activeTab === 'heatmap' ? 'active' : ''}`}
              onClick={() => setActiveTab('heatmap')}
              disabled={!heatmapData}
            >
              Weather Heatmap
            </button>
          </div>

          {activeTab === 'map' && planData && (
            <>
              <MapView routes={planData.routes} recommendedId={planData.recommended_id} />
              <Legend />
            </>
          )}

          {activeTab === 'heatmap' && heatmapData && (
            <HeatmapSlider
              routes={planData.routes}
              heatmapData={heatmapData}
              departure={planData.departure}
            />
          )}

          {!planData && (
            <div className="empty-state">
              <p>Enter your trip details to see routes and weather analysis.</p>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}

export default App
