import React from 'react';
import { Button, Container, Typography, Box } from '@mui/material';
// import { signInWithEmailAndPassword } from 'firebase/auth';
// import { auth } from '../../services/firebase';
// import { useNavigate } from 'react-router-dom';

const Login: React.FC = () => {
    // const navigate = useNavigate();

    const handleLogin = async () => {
        try {
            // temp login for dev
            // await signInWithEmailAndPassword(auth, "admin@iocl.in", "password");
            // For now just console log
            console.log("Login clicked");
        } catch (error) {
            console.error(error);
        }
    };

    return (
        <Container maxWidth="xs">
            <Box sx={{ mt: 8, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                <Typography component="h1" variant="h5">
                    IOCL Attendance - Login
                </Typography>
                <Box component="form" sx={{ mt: 1 }}>
                    <Button
                        fullWidth
                        variant="contained"
                        sx={{ mt: 3, mb: 2 }}
                        onClick={handleLogin}
                    >
                        Sign In with Google
                    </Button>
                </Box>
            </Box>
        </Container>
    );
};

export default Login;
