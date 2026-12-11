const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

export async function planRoute(origin, destination, departure, loadLbs) {
  const response = await fetch(`${API_URL}/plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      origin,
      destination,
      departure,
      load_lbs: loadLbs,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error || 'Routing failed');
  }

  return response.json();
}

export async function getHeatmap(routes, departure) {
  const response = await fetch(`${API_URL}/heatmap`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      routes,
      departure,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error || 'Heatmap failed');
  }

  return response.json();
}
