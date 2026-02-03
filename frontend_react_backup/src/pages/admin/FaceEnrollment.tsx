import React, { useRef, useState, useEffect } from 'react';
import { Box, Typography, Button, LinearProgress, Grid, Paper, Alert } from '@mui/material';
import CameraAltIcon from '@mui/icons-material/CameraAlt';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';

const FaceEnrollment: React.FC = () => {
    const videoRef = useRef<HTMLVideoElement>(null);
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const [stream, setStream] = useState<MediaStream | null>(null);
    const [capturing, setCapturing] = useState(false);
    const [progress, setProgress] = useState(0);
    const [images, setImages] = useState<string[]>([]);
    const [status, setStatus] = useState('Ready');

    useEffect(() => {
        startCamera();
        return () => stopCamera();
    }, []);

    const startCamera = async () => {
        try {
            const mediaStream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
            setStream(mediaStream);
            if (videoRef.current) videoRef.current.srcObject = mediaStream;
        } catch (err) {
            console.error(err);
            setStatus('Camera Error');
        }
    };

    const stopCamera = () => {
        if (stream) stream.getTracks().forEach(t => t.stop());
    };

    const captureImages = () => {
        setCapturing(true);
        setStatus('Capturing...');
        setImages([]);
        setProgress(0);

        let count = 0;
        const interval = setInterval(() => {
            if (count >= 20) {
                clearInterval(interval);
                setCapturing(false);
                setStatus('Completed! 20 Images Captured.');
                return;
            }

            if (videoRef.current && canvasRef.current) {
                const ctx = canvasRef.current.getContext('2d');
                if (ctx) {
                    ctx.drawImage(videoRef.current, 0, 0, 640, 480);
                    const dataUrl = canvasRef.current.toDataURL('image/jpeg');
                    setImages(prev => [...prev, dataUrl]);
                }
            }

            count++;
            setProgress((count / 20) * 100);
        }, 500); // Capture every 500ms
    };

    return (
        <Box sx={{ p: 3, maxWidth: 900, mx: 'auto' }}>
            <Typography variant="h4" gutterBottom>Face Enrollment</Typography>

            <Typography>Captured: {images.length} / 20</Typography>
            <Grid container spacing={3}>
                <Grid xs={12} md={8}>
                    <Paper sx={{ position: 'relative', bgcolor: 'black', height: 480, overflow: 'hidden' }}>
                        <video ref={videoRef} autoPlay muted style={{ width: '100%', height: '100%', objectFit: 'cover', transform: 'scaleX(-1)' }} />
                        <canvas ref={canvasRef} width={640} height={480} style={{ display: 'none' }} />
                    </Paper>
                </Grid>

                <Grid xs={12} md={4}>
                    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', gap: 2 }}>
                        <Typography variant="h6">Status: {status}</Typography>

                        {capturing && <LinearProgress variant="determinate" value={progress} />}

                        <Button
                            variant="contained"
                            size="large"
                            startIcon={progress === 100 ? <CheckCircleIcon /> : <CameraAltIcon />}
                            onClick={captureImages}
                            disabled={capturing || progress === 100}
                        >
                            {capturing ? 'Capturing...' : (progress === 100 ? 'Done' : 'Start Capture')}
                        </Button>

                        {progress === 100 && (
                            <Button variant="outlined" onClick={() => { setProgress(0); setImages([]); setStatus('Ready'); }}>
                                Retake
                            </Button>
                        )}

                        <Alert severity="info">
                            Please rotate your head slightly while capturing to cover differnt angles.
                        </Alert>
                    </Box>
                </Grid>
            </Grid>
        </Box>
    );
};

export default FaceEnrollment;
