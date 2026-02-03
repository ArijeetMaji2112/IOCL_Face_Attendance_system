import React, { Component } from 'react';
import type { ErrorInfo, ReactNode } from 'react';
import ReactDOM from 'react-dom/client'
import { Provider } from 'react-redux'
import { ThemeProvider, CssBaseline, Typography, Box } from '@mui/material'
import App from './App.tsx'
import { store } from './app/store.ts'
import theme from './theme/index.ts'
import './index.css'

class ErrorBoundary extends Component<{ children: ReactNode }, { hasError: boolean; error: Error | null }> {
  constructor(props: { children: ReactNode }) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error("Uncaught error:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <Box sx={{ p: 4, bgcolor: '#f44336', color: 'white', height: '100vh' }}>
          <Typography variant="h4">Something went wrong.</Typography>
          <Typography variant="body1" component="pre">{this.state.error?.toString()}</Typography>
        </Box>
      );
    }

    return this.props.children;
  }
}

import ConfigError from './pages/ConfigError';

const firebaseApiKey = import.meta.env.VITE_FIREBASE_API_KEY;
const isConfigValid = firebaseApiKey && firebaseApiKey !== 'your_api_key' && firebaseApiKey !== '';

const root = ReactDOM.createRoot(document.getElementById('root')!);

if (!isConfigValid) {
  root.render(
    <React.StrictMode>
      <ConfigError />
    </React.StrictMode>
  );
} else {
  root.render(
    <React.StrictMode>
      <ErrorBoundary>
        <Provider store={store}>
          <ThemeProvider theme={theme}>
            <CssBaseline />
            <App />
          </ThemeProvider>
        </Provider>
      </ErrorBoundary>
    </React.StrictMode>,
  )
}
