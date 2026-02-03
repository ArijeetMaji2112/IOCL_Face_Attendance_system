/**
 * Singleton AuthState to manage user session
 */
class AuthState {
    constructor() {
        this.currentUser = null;
        this.token = localStorage.getItem('authToken');
        this.listeners = [];
        this.init();
    }

    init() {
        const storedUser = localStorage.getItem('userEmail');
        if (storedUser && this.token) {
            this.currentUser = { email: storedUser };
        }
    }

    setSession(user, token) {
        this.currentUser = user;
        this.token = token;
        localStorage.setItem('authToken', token);
        localStorage.setItem('userEmail', user.email);
        this.notify();
    }

    clearSession() {
        this.currentUser = null;
        this.token = null;
        localStorage.removeItem('authToken');
        localStorage.removeItem('userEmail');
        this.notify();
    }

    isAuthenticated() {
        return !!this.token;
    }

    getToken() {
        return this.token;
    }

    // Simple Pub/Sub for UI updates
    subscribe(listener) {
        this.listeners.push(listener);
        listener(this.currentUser); // Initial callback
    }

    notify() {
        this.listeners.forEach(listener => listener(this.currentUser));
    }
}

// Export singleton instance
export const authState = new AuthState();
