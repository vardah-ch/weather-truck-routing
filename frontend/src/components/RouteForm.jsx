import React, { useState, useEffect } from 'react'
import './RouteForm.css'

function RouteForm({ onPlan, loading }) {
  const [origin, setOrigin] = useState('')
  const [destination, setDestination] = useState('')
  const [departure, setDeparture] = useState('')
  const [loadLbs, setLoadLbs] = useState('20000')

  useEffect(() => {
    const now = new Date()
    const isoString = now.toISOString().slice(0, 16)
    setDeparture(isoString)
  }, [])

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!origin || !destination || !departure) {
      alert('Please fill all required fields')
      return
    }

    const departureISO = new Date(departure).toISOString()
    onPlan(origin, destination, departureISO, parseInt(loadLbs))
  }

  return (
    <form className="route-form" onSubmit={handleSubmit}>
      <h2>Trip Details</h2>

      <div className="form-group">
        <label htmlFor="origin">Origin</label>
        <input
          id="origin"
          type="text"
          placeholder="e.g., Dallas, TX"
          value={origin}
          onChange={(e) => setOrigin(e.target.value)}
          disabled={loading}
        />
      </div>

      <div className="form-group">
        <label htmlFor="destination">Destination</label>
        <input
          id="destination"
          type="text"
          placeholder="e.g., Denver, CO"
          value={destination}
          onChange={(e) => setDestination(e.target.value)}
          disabled={loading}
        />
      </div>

      <div className="form-group">
        <label htmlFor="departure">Departure Time</label>
        <input
          id="departure"
          type="datetime-local"
          value={departure}
          onChange={(e) => setDeparture(e.target.value)}
          disabled={loading}
        />
      </div>

      <div className="form-group">
        <label htmlFor="load">Load Weight (lbs)</label>
        <input
          id="load"
          type="number"
          value={loadLbs}
          onChange={(e) => setLoadLbs(e.target.value)}
          disabled={loading}
          min="1000"
          max="150000"
        />
      </div>

      <button type="submit" disabled={loading} className="submit-btn">
        {loading ? 'Planning Route...' : 'Plan Route'}
      </button>
    </form>
  )
}

export default RouteForm
