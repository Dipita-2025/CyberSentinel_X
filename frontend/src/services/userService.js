import api from "../config/api";

const userService = {
  getUsers: async () => {
    const response = await api.get("/users");
    return response.data;
  },

  getApplications: async () => {
    const response = await api.get("/applications");
    return response.data;
  },

  createUser: async (userData) => {
    const response = await api.post("/users", userData);
    return response.data;
  },

  updateUsername: async (oldUsername, newUsername) => {
    const response = await api.put(
      `/users/${encodeURIComponent(oldUsername)}/username`,
      { new_username: newUsername },
    );
    return response.data;
  },

  updateUserRole: async (username, role) => {
    const response = await api.put(
      `/users/${encodeURIComponent(username)}/role`,
      { role_name: role },
    );

    return response.data;
  },

  associateDevice: async (username, deviceId) => {
    const response = await api.post("/admin/device-associations", {
      username,
      device_id: deviceId,
    });
    return response.data;
  },
};

export default userService;
