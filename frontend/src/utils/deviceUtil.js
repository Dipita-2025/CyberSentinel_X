
const DEVICE_ID_KEY = "cybersentinel_device_id";

/**
 * Get the existing device ID or generate a new one.
 */
export const getDeviceId = () => {
  try {
    let deviceId = localStorage.getItem(DEVICE_ID_KEY);

    if (!deviceId) {
      if (crypto.randomUUID) {
        deviceId = crypto.randomUUID();
      } else {
        const values = new Uint8Array(16);
        crypto.getRandomValues(values);

        deviceId = Array.from(values)
          .map((value) => value.toString(16).padStart(2, "0"))
          .join("");
      }

      localStorage.setItem(DEVICE_ID_KEY, deviceId);
    }

    return deviceId;
  } catch (error) {
    console.error("Device identification failed:", error);
    return null;
  }
};

/**
 * Collect basic browser and operating system information.
 */
export const getDeviceInformation = () => {
  const deviceId = getDeviceId();

  if (!deviceId) {
    return null;
  }

  const userAgent = navigator.userAgent || "";
  const platform =
    navigator.userAgentData?.platform ||
    navigator.platform ||
    "Unknown";

  const browser = navigator.userAgentData?.brands
    ?.map((item) => item.brand)
    .filter((brand) => brand !== "Not A Brand")
    .join(", ") || userAgent;

  return {
    device_id: deviceId,
    browser,
    platform,
    user_agent: userAgent,
    language: navigator.language || "Unknown",
  };
};

const deviceUtils = {
  getDeviceId,
  getDeviceInformation,
};

export default deviceUtils;
