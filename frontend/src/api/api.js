/**
 * AquaGuard AI - Frontend API Client
 * Centralized fetch wrappers for backend REST endpoints.
 */

const API_BASE = '/api';

async function handleResponse(response) {
  if (!response.ok) {
    let errorDetail = 'API request failed';
    try {
      const errorData = await response.json();
      errorDetail = errorData.detail || errorData.message || JSON.stringify(errorData);
    } catch (e) {
      errorDetail = response.statusText;
    }
    throw new Error(errorDetail);
  }
  return response.json();
}

export const api = {
  // Health & Summary
  getHealth: () => fetch(`${API_BASE}/health`).then(handleResponse),
  getDashboardSummary: () => fetch(`${API_BASE}/dashboard/summary`).then(handleResponse),
  getZoneStatuses: () => fetch(`${API_BASE}/dashboard/zone-status`).then(handleResponse),
  getDashboardCharts: () => fetch(`${API_BASE}/dashboard/charts`).then(handleResponse),

  // Alerts
  getAlerts: (activeOnly = false) =>
    fetch(`${API_BASE}/alerts?active_only=${activeOnly}&limit=20`).then(handleResponse),
  acknowledgeAlert: (alertId, status = 'ACKNOWLEDGED') =>
    fetch(`${API_BASE}/alerts/${alertId}/acknowledge`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status })
    }).then(handleResponse),
  clearAllAlerts: () =>
    fetch(`${API_BASE}/alerts/clear-all`, { method: 'POST' }).then(handleResponse),

  // Simulation Controls
  startSimulation: (intervalSeconds = 2.0) =>
    fetch(`${API_BASE}/simulation/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ interval_seconds: intervalSeconds })
    }).then(handleResponse),
  stopSimulation: () =>
    fetch(`${API_BASE}/simulation/stop`, { method: 'POST' }).then(handleResponse),
  injectLeak: (sensorId = 'S002', severity = 'SEVERE', abnormalFlow = 16.5) =>
    fetch(`${API_BASE}/simulation/leak-event`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        sensor_id: sensorId,
        severity: severity,
        abnormal_flow_lpm: abnormalFlow
      })
    }).then(handleResponse),
  clearLeak: () =>
    fetch(`${API_BASE}/simulation/clear-leak`, { method: 'POST' }).then(handleResponse),
  getSimulationStatus: () =>
    fetch(`${API_BASE}/simulation/status`).then(handleResponse),

  // ML Lifecycle
  trainModel: () =>
    fetch(`${API_BASE}/model/train`, { method: 'POST' }).then(handleResponse),
  getModelStatus: () =>
    fetch(`${API_BASE}/model/status`).then(handleResponse),

  // Hardware/Manual Telemetry Injection
  sendSensorData: (sensorId, flowRateLpm) =>
    fetch(`${API_BASE}/sensor-data`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        sensor_id: sensorId,
        flow_rate_lpm: parseFloat(flowRateLpm),
        duration_seconds: 15.0
      })
    }).then(handleResponse)
};

