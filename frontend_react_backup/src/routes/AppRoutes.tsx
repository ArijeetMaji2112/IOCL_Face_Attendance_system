import React, { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useDispatch } from 'react-redux';
import { onAuthStateChanged } from 'firebase/auth';
import { auth } from '../services/firebase';
import { setUser, logout } from '../app/slices/authSlice';
import ProtectedRoute from './ProtectedRoute';
import AdminLayout from '../layouts/AdminLayout';
import UserLayout from '../layouts/UserLayout';
// Pages
import Login from '../pages/auth/Login';
import AdminDashboard from '../pages/admin/Dashboard';
import Employees from '../pages/admin/Employees';
import FaceEnrollment from '../pages/admin/FaceEnrollment';
import UserAttendance from '../pages/user/Attendance';

const AppRoutes: React.FC = () => {
    const dispatch = useDispatch();

    useEffect(() => {
        const unsubscribe = onAuthStateChanged(auth, async (user) => {
            if (user) {
                // TODO: Fetch role from Firestore 'users' collection
                // For now, mock role based on email or claim
                const role = 'SUPER_ADMIN'; // Default for dev
                dispatch(setUser({ user: user.toJSON(), role }));
            } else {
                dispatch(logout());
            }
        });

        return () => unsubscribe();
    }, [dispatch]);

    return (
        <BrowserRouter>
            <Routes>
                <Route path="/login" element={<Login />} />

                {/* Admin Routes */}
                <Route element={<ProtectedRoute allowedRoles={['SUPER_ADMIN', 'IOCL_ADMIN']} />}>
                    <Route element={<AdminLayout />}>
                        <Route path="/admin/dashboard" element={<AdminDashboard />} />
                        <Route path="/admin/employees" element={<Employees />} />
                        <Route path="/admin/enroll" element={<FaceEnrollment />} />
                    </Route>
                </Route>

                {/* User Routes */}
                <Route element={<ProtectedRoute allowedRoles={['EMPLOYEE', 'SUPERVISOR', 'SUPER_ADMIN']} />}>
                    <Route element={<UserLayout />}>
                        <Route path="/attendance" element={<UserAttendance />} />
                    </Route>
                </Route>

                <Route path="/" element={<Navigate to="/login" replace />} />
            </Routes>
        </BrowserRouter>
    );
};

export default AppRoutes;
