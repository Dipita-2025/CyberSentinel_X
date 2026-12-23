
import api from "../config/api";

const getSettings = async () => {
  const response = await api.get("/settings");
  return response.data.settings;
};

const getNotificationPreferences = async () => {
  const response = await api.get("/notification-preferences");
  return response.data;
};

const updateSettings = async (settings) => {
  const payload = {
    ...settings,
    sessionTimeout: Number(settings.sessionTimeout),
    maxLoginAttempts: Number(settings.maxLoginAttempts),
    passwordMinLength: Number(settings.passwordMinLength),
    logRetention: Number(settings.logRetention),
  };

  const response = await api.put("/settings", payload);
  return response.data.settings;
};

export {
  getSettings,
  getNotificationPreferences,
  updateSettings,
};
