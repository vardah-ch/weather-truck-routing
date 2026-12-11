# Weather-Aware Truck Routing

A React + Django web app that helps truck drivers choose the safest route based on weather, load weight, and travel time. The app generates 3 route options, analyzes weather conditions along each route, calculates weather risk, and recommends the best route balancing risk and time.

## Features

- **Route Planning**: Enter origin, destination, departure time, and load weight
- **Multi-Route Analysis**: Generates 3 alternative routes using OSRM
- **Weather-Based Risk Assessment**: Samples weather every 10/25/50 miles and calculates risk levels
- **Smart Recommendations**: Lexicographic ranking based on No Travel miles, Severe miles, High miles, average risk, and travel time
- **Interactive Map**: Visualize routes with color-coded risk checkpoints
- **Weather Heatmap**: 0-48 hour weather forecast visualization along route corridors

## Tech Stack

- **Backend**: Django 4.2.7 (Python)
  - Routing: OSRM (Open Source Routing Machine) - public instance
  - Geocoding: Nominatim (OpenStreetMap)
  - Weather: Open-Meteo API (no key required)
  - Caching: Django in-memory cache (10 min)

- **Frontend**: React 18 with Vite
  - Map: react-leaflet + Leaflet.heat
  - Styling: Plain CSS

## Risk Rules (Implemented Exactly)

Risk levels: `Low=0, Moderate=1, High=2, Severe=3, No Travel=4`

### Weather-Based Thresholds

**Wind (mph)**:
- `< 25`: Low
- `25-34`: Moderate
- `35-44`: High
- `45-54`: Severe
- `>= 55`: No Travel

**Rain (in/hr)**:
- `< 0.10`: Low
- `0.10-0.25`: Moderate
- `0.25-0.50`: High
- `0.50-1.00`: Severe
- `> 1.00`: No Travel

**Snow (in/hr)**:
- `< 0.5`: Low
- `0.5-1.0`: Moderate
- `1.0-2.0`: High
- `2.0-3.0`: Severe
- `> 3.0`: No Travel

### Boundary Choices

- **Lower bounds are inclusive**: Rain at 0.25 in/hr is High, wind at 35 mph is High
- **Top thresholds are strict**: Rain at 1.00 is Severe, rain at 1.01 is No Travel, snow at 3.0 is Severe, snow at 3.1 is No Travel

### Load-Based Adjustments

Applied after determining worst weather level:

- `wind >= 55 mph` → No Travel (any load)
- `wind 45-54 mph AND load > 30,000 lb` → No Travel
- `wind 35-44 mph AND load > 40,000 lb` → Raise to at least Severe

## Recommendation Logic

For each route, calculate:
- Miles at each risk level (each checkpoint represents surrounding miles)
- Average mile-weighted risk level
- Total travel time

**Selection tuple (lexicographic order)**:
1. No Travel miles (fewer is better)
2. Severe miles (fewer is better)
3. High miles (fewer is better)
4. Average weighted risk (lower is better)
5. Travel time (shorter is better)

If all routes have No Travel miles, return the least bad one with a warning.

## Checkpoint Spacing (Config Constant)

- Route ≤ 100 miles: every 10 miles
- Route ≤ 500 miles: every 25 miles
- Route > 500 miles: every 50 miles

## ETA Calculation

```
ETA at checkpoint = departure_time + (route_duration * distance_along_route / total_distance)
```

## Setup & Run

### Backend (Django)

1. **Install dependencies**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # or `venv\Scripts\activate` on Windows
   pip install -r requirements.txt
   ```

2. **Run development server**:
   ```bash
   python manage.py runserver
   ```
   The backend will be available at `http://localhost:8000/api`

### Frontend (React)

1. **Install dependencies**:
   ```bash
   cd frontend
   npm install
   ```

2. **Create `.env.local`**:
   ```
   VITE_API_URL=http://localhost:8000/api
   ```

3. **Run development server**:
   ```bash
   npm run dev
   ```
   The frontend will be available at `http://localhost:5173`

## API Endpoints

### POST `/api/plan`

Plan routes with weather analysis.

**Request**:
```json
{
  "origin": "Dallas, TX",
  "destination": "Denver, CO",
  "departure": "2026-12-15T08:00:00Z",
  "load_lbs": 25000
}
```

**Response**:
```json
{
  "origin": { "name": "...", "lat": 32.78, "lon": -96.80 },
  "destination": { "name": "...", "lat": 39.74, "lon": -104.99 },
  "departure": "2026-12-15T08:00:00Z",
  "load_lbs": 25000,
  "routes": [
    {
      "id": "A",
      "distance_miles": 798.5,
      "duration_seconds": 43200,
      "duration_hours": 12.0,
      "geometry": { "type": "LineString", "coordinates": [...] },
      "checkpoints": [
        {
          "lat": 32.78, "lon": -96.80,
          "distance_from_start": 25.0,
          "distance_to_next": 25.0,
          "eta": "2026-12-15T10:30:00Z",
          "wind_mph": 15.2,
          "rain_in_hr": 0.05,
          "snowfall_in_hr": 0.0,
          "level": "Low"
        }
      ],
      "summary": {
        "no_travel_miles": 0,
        "severe_miles": 50.0,
        "high_miles": 150.0,
        "avg_weighted_risk": 1.5
      }
    }
  ],
  "recommended_id": "A",
  "recommendation": "Route A: 50 Severe miles vs 120 on Route B",
  "ranking": [...]
}
```

### GET/POST `/api/heatmap`

Get weather heatmap data for 0-48 hour forecast.

**Request** (POST body or GET params):
```json
{
  "routes": [
    { "geometry": { "type": "LineString", "coordinates": [...] } }
  ],
  "departure": "2026-12-15T08:00:00Z"
}
```

**Response**:
```json
{
  "hours": [
    "2026-12-15T08:00:00+00:00",
    "2026-12-15T09:00:00+00:00",
    ...
  ],
  "grids": {
    "0": [[lat, lon, intensity], ...],
    "1": [[lat, lon, intensity], ...],
    ...
  }
}
```

Where intensity is 0-1 normalized from weather thresholds.

## Assumptions & Limitations

### Assumptions

1. **OSRM Car Profile**: OSRM routing uses the car driving profile, not a truck-specific profile. Routes may not reflect actual truck restrictions (height, weight limits, etc.).

2. **Checkpoint Spacing**: The fixed spacing rule (10/25/50 miles) is a simplified approximation. ETA is linearly interpolated along routes.

3. **Weather Interpolation**: Weather is fetched hourly and interpolated to the nearest hour of checkpoint ETA. No sub-hourly interpolation.

4. **UTC Time**: All times are treated as UTC. Deployment may need timezone configuration.

5. **No Historical Data**: Only forecast data from Open-Meteo is used; no historical weather is considered.

### Limitations

- Routes are generated via OSRM public instance; availability/rate limits may apply
- Nominatim geocoding is rate-limited to 1 request/second
- Weather data is from Open-Meteo forecast; accuracy degrades >7 days ahead
- Heatmap intensity is normalized by No Travel weather thresholds; actual risk calculation also considers load
- No real-time traffic or incidents
- Frontend map rendering is basic; heavy checkpoint counts may impact performance

## Deployment

### Backend (Render.com)

1. Push code to GitHub (without `.env` files, they're in `.gitignore`)
2. Create Render service from repo
3. Use `render.yaml` configuration
4. Set environment variables:
   - `DEBUG=False`
   - `CORS_ALLOWED_ORIGINS=https://your-frontend-domain.com`

### Frontend (Vercel)

1. Push code to GitHub
2. Create Vercel project from repo
3. Set environment variable:
   - `VITE_API_URL=https://your-backend-url.com/api`
4. Deploy

## Testing

Run backend tests:

```bash
cd backend
python -m pytest routing/tests/ -v
```

All 38 tests should pass, covering:
- Risk threshold boundaries (wind, rain, snow)
- Load-based adjustments
- Recommendation lexicographic ordering
- Tie-breaking scenarios

## Project Structure

```
weather-truck-routing/
├── backend/
│   ├── routing/
│   │   ├── risk.py                 # Risk calculation (pure functions)
│   │   ├── recommend.py            # Route recommendation logic (pure)
│   │   ├── geocode.py              # Nominatim integration
│   │   ├── routes.py               # OSRM integration
│   │   ├── weather.py              # Open-Meteo integration
│   │   ├── checkpoint.py           # Checkpoint generation
│   │   ├── heatmap.py              # Heatmap grid generation
│   │   ├── views.py                # Django views
│   │   ├── urls.py                 # URL routing
│   │   └── tests/
│   │       ├── test_risk.py        # Risk tests (38 test cases)
│   │       └── test_recommend.py   # Recommendation tests
│   ├── routing_project/
│   │   ├── settings.py             # Django config (CORS, caching)
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── requirements.txt
│   ├── render.yaml                 # Deployment config
│   └── manage.py

├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx                 # Main component
│   │   ├── App.css
│   │   ├── api.js                  # API client
│   │   └── components/
│   │       ├── RouteForm.jsx       # Trip input form
│   │       ├── MapView.jsx         # Interactive route map
│   │       ├── RouteList.jsx       # Route summaries
│   │       ├── HeatmapSlider.jsx   # 0-48h heatmap
│   │       └── Legend.jsx          # Risk level legend
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   ├── vercel.json                 # Frontend deployment config
│   └── .env.example

├── .gitignore
└── README.md
```

## Notes

- No authentication or user accounts
- No database; all data is stateless
- API responses are cached for 10 minutes (configurable in Django `settings.py`)
- Risk calculation is deterministic; same inputs always produce same results
- Recommendation is deterministic and always reproducible

---

Built with clarity and correctness as primary goals.
