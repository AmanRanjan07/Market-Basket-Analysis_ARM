import axios from 'axios';
import { resolveOfflineGetFallback, notifyOfflineMode } from './offlineFallback';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8081/api';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: block mutations in offline presentation mode & attach JWT token
apiClient.interceptors.request.use((config) => {
  const method = (config.method || 'get').toLowerCase();
  if (typeof window !== 'undefined' && window.__BASKETIQ_OFFLINE_ADMIN__ && method !== 'get') {
    return Promise.reject(new Error('Mutation requests are disabled in Offline Presentation Mode.'));
  }
  const token = localStorage.getItem('smart_grocery_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor: handle 401s, revoke offline admin on reconnect, and serve verified offline snapshots
apiClient.interceptors.response.use(
  (response) => {
    if (window.__BASKETIQ_OFFLINE_SNAPSHOT__ || window.__BASKETIQ_OFFLINE_ADMIN__) {
      notifyOfflineMode(false, true);
    }
    return response;
  },
  async (error) => {
    if (error.response && error.response.status === 401) {
      const currentPath = window.location.pathname;
      if (currentPath !== '/login' && currentPath !== '/register') {
        localStorage.removeItem('smart_grocery_token');
      }
    }

    // Backend unreachable (network error / connection refused) -> try local offline snapshot
    const isNetworkError = !error.response && error.config;
    if (isNetworkError) {
      const offlineData = await resolveOfflineGetFallback(error.config);
      if (offlineData !== null) {
        return {
          data: offlineData,
          status: 200,
          statusText: 'OK (Offline Snapshot)',
          headers: {},
          config: error.config,
        };
      }
    }

    return Promise.reject(error);
  }
);
