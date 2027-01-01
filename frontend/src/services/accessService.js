import api from "../config/api";

const accessService = {
  requestAccess: async (requestData) => {
    const response = await api.post("/access", requestData);
    return response.data;
  },
};

export default accessService;
