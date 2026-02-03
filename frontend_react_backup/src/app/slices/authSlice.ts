import { createSlice, type PayloadAction } from '@reduxjs/toolkit';

interface AuthState {
    user: any | null; // Firebase User object
    role: 'SUPER_ADMIN' | 'IOCL_ADMIN' | 'SUPERVISOR' | 'EMPLOYEE' | null;
    loading: boolean;
    error: string | null;
}

const initialState: AuthState = {
    user: null,
    role: null,
    loading: true,
    error: null,
};

const authSlice = createSlice({
    name: 'auth',
    initialState,
    reducers: {
        setUser: (state, action: PayloadAction<{ user: any; role: any }>) => {
            state.user = action.payload.user;
            state.role = action.payload.role;
            state.loading = false;
            state.error = null;
        },
        setLoading: (state, action: PayloadAction<boolean>) => {
            state.loading = action.payload;
        },
        setError: (state, action: PayloadAction<string>) => {
            state.error = action.payload;
            state.loading = false;
        },
        logout: (state) => {
            state.user = null;
            state.role = null;
            state.loading = false;
        },
    },
});

export const { setUser, setLoading, setError, logout } = authSlice.actions;

export default authSlice.reducer;
