import axios from 'axios';
import { refresh } from '@descope/react-sdk';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
  // Enable credentials to send cookies with requests
  withCredentials: true,
});

// Add response interceptor for error handling and token refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    
    // If we get a 401 and haven't already tried to refresh
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      try {
        // Try to refresh the session (this will update the cookie automatically)
        await refresh();
        
        // Retry the original request (cookies will be automatically included)
        return api(originalRequest);
      } catch (refreshError) {
        console.error('Token refresh failed:', refreshError);
        // Redirect to login if refresh fails
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }
    
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

// API functions
export const apiService = {
  // Profile management
  getProfile: () => api.get('/profile'),
  updateProfile: (data: any) => api.put('/profile', data),
  
  // Deployment configuration
  getDeploymentConfig: () => api.get('/deployment-config'),
  
  // Submissions
  getSubmissions: () => api.get('/submissions'),
  getSubmission: (id: number) => api.get(`/submissions/${id}`),
  createSubmission: (data: { notion_url: string }) => api.post('/submissions', data),
  retrySubmission: (id: number) => api.post(`/submissions/${id}/retry`),
};

export default apiService; 