import axios from 'axios';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 8000,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Normalize Axios errors into a consistent human-readable object.
 */
export function extractApiError(err) {
  if (err.code === 'ECONNABORTED') {
    return 'Request timed out while contacting STRIDE backend.';
  }
  if (!err.response) {
    return `Cannot reach STRIDE backend at ${API_BASE_URL}. Ensure FastAPI is running.`;
  }
  const detail = err.response.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => `${d.loc?.join('.') || 'field'}: ${d.msg}`).join('; ');
  }
  return `Backend error (${err.response.status})`;
}

export const strideApi = {
  getRoot: () => apiClient.get('/').then((r) => r.data),
  getHealth: () => apiClient.get('/health').then((r) => r.data),

  // Sensor telemetry
  postSensorData: (payload) => apiClient.post('/api/sensor-data', payload).then((r) => r.data),
  getLatestSensors: () => apiClient.get('/api/sensor-data/latest').then((r) => r.data),
  getSensorHistory: (roadId, limit = 50) =>
    apiClient.get(`/api/sensor-data/history/${roadId}`, { params: { limit } }).then((r) => r.data),

  // Roads & analysis
  getRoads: () => apiClient.get('/api/roads').then((r) => r.data),
  getRoadRisk: (roadId) => apiClient.get(`/api/roads/${roadId}/risk`).then((r) => r.data),
  getRoadAnalysis: (roadId) => apiClient.get(`/api/analysis/${roadId}`).then((r) => r.data),
  getVehicleAnalysis: (roadId) => apiClient.get(`/api/analysis/${roadId}/vehicles`).then((r) => r.data),
  getSpeedAdvisory: (roadId) => apiClient.get(`/api/analysis/${roadId}/speed`).then((r) => r.data),
  getForecast: (roadId) => apiClient.get(`/api/forecast/${roadId}`).then((r) => r.data),

  // Routing
  calculateRoute: (payload) => apiClient.post('/api/routes/calculate', payload).then((r) => r.data),

  // Municipal & Dashboard
  getRepairPriority: () => apiClient.get('/api/municipal/repair-priority').then((r) => r.data),
  getDashboardSummary: () => apiClient.get('/api/dashboard/summary').then((r) => r.data),
};
