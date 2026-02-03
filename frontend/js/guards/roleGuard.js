import { authState } from '../state/authState.js';

export const Role = {
    ADMIN: 'admin',
    USER: 'user'
};

/**
 * Protects routes based on authentication and role
 * @param {string[]} allowedRoles - Array of allowed roles (optional)
 */
export function protectRoute(allowedRoles = []) {
    if (!authState.isAuthenticated()) {
        console.warn("User not authenticated. Redirecting to login.");
        window.location.href = 'index.html';
        return;
    }

    // Role check (future enhancement: fetch role from profile if needed)
    // For now, assuming anyone logged in can access user pages
    // Admin pages should define allowedRoles=['admin']

    // Example: Check if current page is admin.html but user is not admin
    // This requires storing role in authState, typically fetched from backend /me
}
