
import axios from "axios";
import store from "../Store/store";
import { logout } from "../Store/Slice/authSlice";

const api = axios.create({
  baseURL: "http://127.0.0.1:8000",
  timeout: 15000,
  headers: {
    Accept: "application/json",
    "Content-Type": "application/json",
  },
});

let isRedirecting = false;

// Attach authentication token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("access_token");

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    const role = store.getState().auth.user?.role;

    if (role) {
      config.headers["X-User-Role"] = role;
    }

    return config;
  },
  (error) => Promise.reject(error),
);

// Handle authentication errors globally
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const requestUrl = error.config?.url || "";

    // Do not treat incorrect login credentials as session expiry
    const isLoginRequest = requestUrl.endsWith("/login");

    if (status === 401 && !isLoginRequest && !isRedirecting) {
      isRedirecting = true;

      // Clear Redux authentication
      store.dispatch(logout());

      // Clear stored authentication data
      localStorage.removeItem("access_token");
      localStorage.removeItem("auth_user");

      // Redirect to login
      if (window.location.pathname !== "/login") {
        window.location.replace("/login");
      } else {
        isRedirecting = false;
      }
    }

    return Promise.reject(error);
  },
);

export default api;
