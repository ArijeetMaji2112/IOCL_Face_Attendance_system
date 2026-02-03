import React, { useState } from 'react';
import { Box, Typography, Button, Paper, TextField, Dialog, DialogTitle, DialogContent, DialogActions, MenuItem } from '@mui/material';
import { DataGrid, GridColDef, GridToolbar } from '@mui/x-data-grid';
import AddIcon from '@mui/icons-material/Add';

// Mock Data
const initialRows = [
    { id: 1, name: 'Rahul Sharma', empId: 'IOC001', department: 'Operations', role: 'Supervisor', shift: 'A' },
    { id: 2, name: 'Amit Verma', empId: 'IOC002', department: 'Maintenance', role: 'Employee', shift: 'B' },
    { id: 3, name: 'Priya Singh', empId: 'IOC003', department: 'Safety', role: 'Employee', shift: 'A' },
];

const Employees: React.FC = () => {
    const [rows, setRows] = useState(initialRows);
    const [open, setOpen] = useState(false);
    const [newEmp, setNewEmp] = useState({ name: '', empId: '', department: 'Operations', role: 'Employee', shift: 'A' });

    const handleAdd = () => {
        setRows([...rows, { ...newEmp, id: rows.length + 1 }]);
        setOpen(false);
    };

    const columns: GridColDef[] = [
        { field: 'empId', headerName: 'Employee ID', width: 130 },
        { field: 'name', headerName: 'Name', width: 200 },
        { field: 'department', headerName: 'Department', width: 150 },
        { field: 'role', headerName: 'Role', width: 150 },
        { field: 'shift', headerName: 'Shift', width: 100 },
    ];

    return (
        <Box sx={{ height: 600, width: '100%' }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 2 }}>
                <Typography variant="h4">Employee Management</Typography>
                <Button variant="contained" startIcon={<AddIcon />} onClick={() => setOpen(true)}>
                    Add Employee
                </Button>
            </Box>
            <Paper sx={{ height: 500, width: '100%' }}>
                <DataGrid
                    rows={rows}
                    columns={columns}
                    slots={{ toolbar: GridToolbar }}
                    checkboxSelection
                    disableRowSelectionOnClick
                />
            </Paper>

            {/* Add Employee Dialog */}
            <Dialog open={open} onClose={() => setOpen(false)}>
                <DialogTitle>Add New Employee</DialogTitle>
                <DialogContent>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, mt: 1, minWidth: 300 }}>
                        <TextField label="Name" fullWidth value={newEmp.name} onChange={(e) => setNewEmp({ ...newEmp, name: e.target.value })} />
                        <TextField label="Employee ID" fullWidth value={newEmp.empId} onChange={(e) => setNewEmp({ ...newEmp, empId: e.target.value })} />
                        <TextField select label="Department" fullWidth value={newEmp.department} onChange={(e) => setNewEmp({ ...newEmp, department: e.target.value })}>
                            <MenuItem value="Operations">Operations</MenuItem>
                            <MenuItem value="Maintenance">Maintenance</MenuItem>
                            <MenuItem value="Safety">Safety</MenuItem>
                            <MenuItem value="Admin">Admin</MenuItem>
                        </TextField>
                        <TextField select label="Role" fullWidth value={newEmp.role} onChange={(e) => setNewEmp({ ...newEmp, role: e.target.value })}>
                            <MenuItem value="Employee">Employee</MenuItem>
                            <MenuItem value="Supervisor">Supervisor</MenuItem>
                            <MenuItem value="IOCL_ADMIN">IOCL Admin</MenuItem>
                        </TextField>
                    </Box>
                </DialogContent>
                <DialogActions>
                    <Button onClick={() => setOpen(false)}>Cancel</Button>
                    <Button onClick={handleAdd} variant="contained">Add</Button>
                </DialogActions>
            </Dialog>
        </Box>
    );
};

export default Employees;
