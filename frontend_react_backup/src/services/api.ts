import axios from 'axios';

const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1',
    headers: {
        'Content-Type': 'application/json',
    },
});

// Interceptor to add Device/User Token
api.interceptors.request.use((config) => {
    // TODO: Add Authorization header from Firebase Auth
    return config;
});

export default api;
