const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const API = {
  base: API_BASE,
  auth: {
    register: `${API_BASE}/api/v1/auth/register`,
    login: `${API_BASE}/api/v1/auth/login`,
    me: `${API_BASE}/api/v1/auth/me`,
  },
  slots: `${API_BASE}/api/v1/slots`,
  query: `${API_BASE}/api/v1/query`,
  knowledge: {
    upload: `${API_BASE}/api/v1/knowledge/upload`,
    collections: `${API_BASE}/api/v1/knowledge/collections`,
  },
  customerSettings: `${API_BASE}/api/v1/customer-settings`,
  dashboard: {
    metrics: `${API_BASE}/api/v1/dashboard/metrics`,
    health: `${API_BASE}/api/v1/dashboard/health`,
  },
};
