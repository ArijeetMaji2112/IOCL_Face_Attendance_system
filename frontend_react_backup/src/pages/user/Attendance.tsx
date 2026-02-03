import React, { useRef, useEffect, useState } from 'react';
import { Box, Typography, Button, Paper, Alert } from '@mui/material';
import CameraAltIcon from '@mui/icons-material/CameraAlt';

const Attendance: React.FC = () => {
    const videoRef = useRef<HTMLVideoElement>(null);
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const [stream, setStream] = useState<MediaStream | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [status, setStatus] = useState<string>('Ready');

    useEffect(() => {
        startCamera();
        return () => {
            stopCamera();
        };
    }, []);

    const startCamera = async () => {
        try {
            const mediaStream = await navigator.mediaDevices.getUserMedia({
                video: { width: 640, height: 480 }
            });
            setStream(mediaStream);
            if (videoRef.current) {
                videoRef.current.srcObject = mediaStream;
            }
            setError(null);
        } catch (err) {
            console.error("Error accessing camera:", err);
            setError("Could not access camera. Please allow permissions.");
        }
    };

    const stopCamera = () => {
        if (stream) {
            stream.getTracks().forEach(track => track.stop());
            setStream(null);
        }
    };

    const handleCapture = () => {
        // Here we would capture the frame and send to backend
        // For now, just a stub
        setStatus('Processing...');
        setTimeout(() => {
            setStatus('Marked Present (Mock)');
        }, 1000);
    };

    return (
        <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2 }}>
            <Typography variant="h5">Face Attendance</Typography>

            {error && <Alert severity="error">{error}</Alert>}

            <Paper elevation={3} sx={{ position: 'relative', width: 640, height: 480, overflow: 'hidden', bgcolor: 'black' }}>
                <video
                    ref={videoRef}
                    autoPlay
                    muted
                    playsInline
                    style={{ width: '100%', height: '100%', objectFit: 'cover', transform: 'scaleX(-1)' }}
                />
                <canvas
                    ref={canvasRef}
                    width={640}
                    height={480}
                    style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%' }}
                />
            </Paper>

            <Typography variant="h6" color={status.includes('Present') ? 'success.main' : 'textSecondary'}>
                Status: {status}
            </Typography>

            <Box sx={{ display: 'flex', gap: 2 }}>
                <Button variant="contained" color="secondary" startIcon={<CameraAltIcon />} onClick={handleCapture}>
                    Mark Attendance
                </Button>
                <Button variant="outlined" onClick={() => window.location.reload()}>
                    Refresh Camera
                </Button>
            </Box>
        </Box>
    );
};

export default Attendance;
