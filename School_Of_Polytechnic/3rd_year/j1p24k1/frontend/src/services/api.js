import axios from 'axios';
import { auth } from '../firebase';

// Axios instance with base URL and auth interceptor
const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach ID token to every request (supports local demo mode and Firebase)
api.interceptors.request.use(
  async (config) => {
    let token = localStorage.getItem('smartattend_token');
    if (!token) {
      try {
        const user = auth.currentUser;
        if (user) {
          token = await user.getIdToken();
        }
      } catch (e) {
        // Firebase not ready
      }
    }
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired — redirect to login
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export default api;
