import React from 'react'
import './RouteList.css'

function RouteList({ routes, recommendedId, recommendation }) {
  if (!routes || routes.length === 0) return null

  return (
    <div className="route-list">
      <h2>Routes</h2>
      {recommendation && (
        <div className="recommendation-box">
          <strong>Recommended:</strong> {recommendation}
        </div>
      )}
      <div className="routes-container">
        {routes.map((route) => (
          <div
            key={route.id}
            className={`route-card ${route.id === recommendedId ? 'recommended' : ''}`}
          >
            <div className="route-header">
              <h3>Route {route.id}</h3>
              {route.id === recommendedId && <span className="badge">RECOMMENDED</span>}
            </div>
            <div className="route-stats">
              <div className="stat">
                <span className="label">Distance:</span>
                <span className="value">{route.distance_miles} mi</span>
              </div>
              <div className="stat">
                <span className="label">Time:</span>
                <span className="value">{route.duration_hours} hrs</span>
              </div>
            </div>
            <div className="risk-summary">
              <div className="risk-item">
                <span className="risk-label">No Travel:</span>
                <span className="risk-value">{route.summary.no_travel_miles} mi</span>
              </div>
              <div className="risk-item">
                <span className="risk-label">Severe:</span>
                <span className="risk-value">{route.summary.severe_miles} mi</span>
              </div>
              <div className="risk-item">
                <span className="risk-label">High:</span>
                <span className="risk-value">{route.summary.high_miles} mi</span>
              </div>
              <div className="risk-item">
                <span className="risk-label">Avg Risk:</span>
                <span className="risk-value">{route.summary.avg_weighted_risk.toFixed(1)}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default RouteList
