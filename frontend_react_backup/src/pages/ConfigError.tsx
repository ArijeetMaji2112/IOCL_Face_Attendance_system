import React from 'react';
import { Box, Typography, Paper, List, ListItem, ListItemText } from '@mui/material';

const ConfigError: React.FC = () => {
    return (
        <Box
            sx={{
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                minHeight: '100vh',
                bgcolor: '#f5f5f5',
                p: 2
            }}
        >
            <Paper elevation={3} sx={{ p: 4, maxWidth: 600, width: '100%' }}>
                <Typography variant="h4" color="error" gutterBottom>
                    Configuration Required
                </Typography>
                <Typography variant="body1" paragraph>
                    The application cannot start because the Firebase configuration is missing or invalid.
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                    Please ensure your <code>frontend/.env</code> file is populated with the following keys:
                </Typography>

                <Box sx={{ bgcolor: '#eee', p: 2, borderRadius: 1, mb: 2 }}>
                    <List dense>
                        <ListItem><ListItemText primary="VITE_FIREBASE_API_KEY" /></ListItem>
                        <ListItem><ListItemText primary="VITE_FIREBASE_AUTH_DOMAIN" /></ListItem>
                        <ListItem><ListItemText primary="VITE_FIREBASE_PROJECT_ID" /></ListItem>
                        <ListItem><ListItemText primary="VITE_FIREBASE_STORAGE_BUCKET" /></ListItem>
                        <ListItem><ListItemText primary="VITE_FIREBASE_MESSAGING_SENDER_ID" /></ListItem>
                        <ListItem><ListItemText primary="VITE_FIREBASE_APP_ID" /></ListItem>
                    </List>
                </Box>

                <Typography variant="caption" display="block">
                    Current API Key: {import.meta.env.VITE_FIREBASE_API_KEY ? 'Set' : 'Missing'}
                </Typography>
            </Paper>
        </Box>
    );
};

export default ConfigError;
