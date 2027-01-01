import { createSlice } from "@reduxjs/toolkit";

const initialState = {
  user: null,
  permissions: [],
  isAuthenticated: false,
  status: "idle",
  error: null,
};

const authSlice = createSlice({
  name: "auth",
  initialState,

  reducers: {
    setCredentials: (state, action) => {
      const user = action.payload.user;

      state.user = {
        username: user?.username || "",
        full_name: user?.full_name || "",
        email: user?.email || "",
        phone: user?.phone || "",
        department: user?.department || "",
        role: user?.role || "",
        is_active: user?.is_active ?? null,
        created_at: user?.created_at || null,
        agent_device_id: user?.agent_device_id || null,
      };

      state.permissions = action.payload.permissions ?? [];
      state.isAuthenticated = true;
      state.status = "succeeded";
      state.error = null;
    },

    updateUser: (state, action) => {
      if (state.user) {
        state.user = {
          ...state.user,
          ...action.payload,
        };
      }
    },

    setPermissions: (state, action) => {
      state.permissions = action.payload ?? [];
    },

    setAuthStatus: (state, action) => {
      state.status = action.payload;
    },

    setAuthError: (state, action) => {
      state.error = action.payload;
      state.status = "failed";
    },

    clearAuthError: (state) => {
      state.error = null;
    },

    logout: (state) => {
      state.user = null;
      state.permissions = [];
      state.isAuthenticated = false;
      state.status = "idle";
      state.error = null;
    },
  },
});

export const {
  setCredentials,
  updateUser,
  setPermissions,
  setAuthStatus,
  setAuthError,
  clearAuthError,
  logout,
} = authSlice.actions;

export default authSlice.reducer;
