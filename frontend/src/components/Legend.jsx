import React from 'react'
import './Legend.css'

function Legend() {
  const risks = [
    { level: 'Low', color: '#4caf50' },
    { level: 'Moderate', color: '#ff9800' },
    { level: 'High', color: '#ff5722' },
    { level: 'Severe', color: '#f44336' },
    { level: 'No Travel', color: '#9c27b0' },
  ]

  return (
    <div className="legend">
      <h3>Risk Levels</h3>
      <div className="legend-items">
        {risks.map((risk) => (
          <div key={risk.level} className="legend-item">
            <div className="legend-color" style={{ backgroundColor: risk.color }}></div>
            <span>{risk.level}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

export default Legend
