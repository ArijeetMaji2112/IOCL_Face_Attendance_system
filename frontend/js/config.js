// Firebase Configuration
const firebaseConfig = {
    apiKey: "AIzaSyDrH02kp4GTsuYUODHgZKftWqtjpgiRayc",
    authDomain: "iocl-attendance-system.firebaseapp.com",
    projectId: "iocl-attendance-system",
    storageBucket: "iocl-attendance-system.appspot.com",
    messagingSenderId: "995740055182",
    appId: "1:995740055182:web:f06507c740181386477bdf"
};

// API Configuration
const API_URL = "http://localhost:8000/api/v1";

// Export for usage in other files (if using modules) or just global
window.APP_CONFIG = {
    firebaseConfig,
    API_URL
};
