import React from 'react';
import { Grid, Paper, Typography, Box } from '@mui/material';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const data = [
    { name: 'Shift A', Present: 400, Absent: 24, Late: 10 },
    { name: 'Shift B', Present: 300, Absent: 13, Late: 5 },
    { name: 'Shift C', Present: 200, Absent: 8, Late: 2 },
];

const SummaryCard: React.FC<{ title: string; count: string; color: string }> = ({ title, count, color }) => (
    <Paper sx={{ p: 2, display: 'flex', flexDirection: 'column', height: 140, borderLeft: `6px solid ${color}` }}>
        <Typography component="h2" variant="h6" color="primary" gutterBottom>
            {title}
        </Typography>
        <Typography component="p" variant="h3">
            {count}
        </Typography>
    </Paper>
);

const Dashboard: React.FC = () => {
    return (
        <Box>
            <Typography variant="h4" gutterBottom>
                Attendance Overview
            </Typography>
            <Grid container spacing={3} sx={{ mb: 4 }}>
                <Grid item xs={12} md={4} lg={3}>
                    <SummaryCard title="Total Employees" count="1,240" color="#004F9F" />
                </Grid>
                <Grid item xs={12} md={4} lg={3}>
                    <SummaryCard title="Present Today" count="1,150" color="#2e7d32" />
                </Grid>
                <Grid item xs={12} md={4} lg={3}>
                    <SummaryCard title="Absent" count="45" color="#d32f2f" />
                </Grid>
                <Grid item xs={12} md={4} lg={3}>
                    <SummaryCard title="Late Arrivals" count="12" color="#F37021" />
                </Grid>
            </Grid>

            <Grid container spacing={3}>
                <Grid item xs={12} lg={8}>
                    <Paper sx={{ p: 2, display: 'flex', flexDirection: 'column', height: 400 }}>
                        <Typography variant="h6" gutterBottom>
                            Shift-wise Attendance
                        </Typography>
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={data}>
                                <CartesianGrid strokeDasharray="3 3" />
                                <XAxis dataKey="name" />
                                <YAxis />
                                <Tooltip />
                                <Legend />
                                <Bar dataKey="Present" fill="#004F9F" />
                                <Bar dataKey="Absent" fill="#d32f2f" />
                                <Bar dataKey="Late" fill="#F37021" />
                            </BarChart>
                        </ResponsiveContainer>
                    </Paper>
                </Grid>
                <Grid item xs={12} lg={4}>
                    {/* Future: Recent Activity Log */}
                    <Paper sx={{ p: 2, display: 'flex', flexDirection: 'column', height: 400 }}>
                        <Typography variant="h6" gutterBottom>
                            Recent Alerts
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                            • Unauthorized access attempt at Gate 2 (10:00 AM)
                        </Typography>
                        <Box sx={{ my: 1 }} />
                        <Typography variant="body2" color="text.secondary">
                            • Camera 4 offline (Refinery Block B)
                        </Typography>
                    </Paper>
                </Grid>
            </Grid>
        </Box>
    );
};

export default Dashboard;
