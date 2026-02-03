import { authState } from '../state/authState.js';
import '../config.js';

const BASE_URL = window.APP_CONFIG.API_URL;

class ApiService {
    async request(endpoint, options = {}) {
        const token = authState.getToken();

        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };

        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const config = {
            ...options,
            headers
        };

        try {
            const response = await fetch(`${BASE_URL}${endpoint}`, config);

            // Global 401 request handling
            if (response.status === 401) {
                console.warn("Unauthorized access. Clearing session.");
                authState.clearSession();
                window.location.href = 'index.html';
                throw new Error("Unauthorized");
            }

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || `HTTP Error ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error("API Request Failed:", error);
            throw error;
        }
    }

    get(endpoint) {
        return this.request(endpoint, { method: 'GET' });
    }

    post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    put(endpoint, data) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    }
}

export const apiService = new ApiService();
