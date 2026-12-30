
import api from "../config/api";
import { getDeviceInformation } from "../utils";

const login = async (credentials) => {
  const deviceInfo = getDeviceInformation();

  const response = await api.post("/login", {
    ...credentials,
    device_info: deviceInfo,
  });

  const data = response.data;

  if (!data.access_token) {
    throw new Error("Authentication token not received");
  }

  localStorage.setItem("access_token", data.access_token);

  return {
    username: data.username,
    role: data.role,
  };
};

const getCurrentUser = async () => {
  try {
    const response = await api.get("/get-user");

    return {
      username: response.data.username,
      role: response.data.role,
    };
  } catch (error) {
    if (error.response?.status === 401) {
      logout();
    }

    throw error;
  }
};

const getMyApplications = async () => {
  const response = await api.get("/my-applications");
  return response.data;
};

const logout = () => {
  localStorage.removeItem("access_token");
};

const authService = {
  login,
  getCurrentUser,
  getMyApplications,
  logout,
};

export default authService;
