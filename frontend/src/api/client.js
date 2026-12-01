/**
 * BhuvanRakshak AI REST API client with JWT session management.
 */

const TOKEN_KEY = 'bhuvanrakshak_jwt';
const USER_KEY = 'bhuvanrakshak_user';

export function getStoredAuth() {
  const token = localStorage.getItem(TOKEN_KEY);
  const rawUser = localStorage.getItem(USER_KEY);
  return {
    token,
    user: rawUser ? JSON.parse(rawUser) : null,
  };
}

export function setStoredAuth(data) {
  localStorage.setItem(TOKEN_KEY, data.access_token);
  localStorage.setItem(
    USER_KEY,
    JSON.stringify({
      username: data.username,
      full_name: data.full_name,
      role: data.role,
      organization: data.organization,
    })
  );
}

export function clearStoredAuth() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function request(path, options = {}) {
  const { token } = getStoredAuth();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const resp = await fetch(path, { ...options, headers });
  if (!resp.ok) {
    let message = `HTTP ${resp.status}`;
    try {
      const err = await resp.json();
      message = err.detail || message;
    } catch {
      // ignore json parse error
    }
    throw new Error(message);
  }
  const contentType = resp.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return resp.json();
  }
  return resp;
}

export const api = {
  demoLogin: async () => {
    const data = await request('/api/auth/demo-token', { method: 'POST' });
    setStoredAuth(data);
    return data;
  },
  login: async (username, password) => {
    const data = await request('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    setStoredAuth(data);
    return data;
  },
  getOverview: () => request('/api/overview'),
  getSatelliteLayers: (region = '', includeLive = true) =>
    request(`/api/satellite/layers?include_live=${includeLive}&region=${encodeURIComponent(region)}`),
  uploadDroneMedia: (formData) =>
    request('/api/upload', { method: 'POST', body: formData }),
  loadSampleUpload: (mediaKind = 'video') =>
    request(`/api/upload/sample?media_kind=${mediaKind}`, { method: 'POST' }),
  analyzeUpload: (payload) =>
    request('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getDetections: (uploadId = null) =>
    request(`/api/detections${uploadId ? `?upload_id=${uploadId}` : ''}`),
  getZones: () => request('/api/zones'),
  getAgentsStatus: (runId = null) =>
    request(`/api/agents/status${runId ? `?run_id=${encodeURIComponent(runId)}` : ''}`),
  getMapData: () => request('/api/geospatial/map-data'),
  submitNavicTelemetry: (payload) =>
    request('/api/geospatial/navic', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  evaluateGeorefAccuracy: (payload) =>
    request('/api/geospatial/evaluate-accuracy', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getRecommendations: () => request('/api/recommendations'),
  approveRecommendation: (id, decision, approval_notes) =>
    request(`/api/recommendations/${id}/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision, approval_notes }),
    }),
  getResources: () => request('/api/resources'),
  addResource: (payload) =>
    request('/api/resources', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getReportPreview: (reportType = 'disaster') =>
    request(`/api/reports?report_type=${reportType}&format=json`),
};
