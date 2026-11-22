import api from "../config/api";

const logService = {
  getLogs: async () => {
    const response = await api.get("/logs");
    return response.data;
  },
  getMyAccessHistory: async () => {
    const response = await api.get("/my-access-history");
    return response.data;
  },
};

export default logService;
