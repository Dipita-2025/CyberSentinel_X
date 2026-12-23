
import { useEffect, useState } from "react";
import { RotateCcw, Save } from "lucide-react";
import { useDispatch } from "react-redux";

import {
  Card,
  Input,
  Select,
  Checkbox,
  Button,
  Loader,
} from "../../components/ui";

import { showNotification } from "../../Store/Slice/notificationSlice";

import {
  getSettings,
  updateSettings,
} from "../../services/settingsService";

const DEFAULT_SETTINGS = {
  platformName: "CyberSentinel",
  organizationName: "CyberSentinel Organization",
  timezone: "Asia/Kolkata",

  sessionTimeout: "30",
  maxLoginAttempts: "5",
  passwordMinLength: "8",
  requireStrongPassword: true,
  enableTwoFactor: false,

  securityAlerts: true,
  accessRequestAlerts: true,
  systemNotifications: true,

  maintenanceMode: false,
  logRetention: "90",
};

const timezoneOptions = [
  { value: "Asia/Kolkata", label: "India Standard Time (IST)" },
  { value: "UTC", label: "Coordinated Universal Time (UTC)" },
  { value: "America/New_York", label: "Eastern Time (ET)" },
  { value: "Europe/London", label: "Greenwich Mean Time (GMT)" },
];

const retentionOptions = [
  { value: "30", label: "30 Days" },
  { value: "60", label: "60 Days" },
  { value: "90", label: "90 Days" },
  { value: "180", label: "180 Days" },
  { value: "365", label: "365 Days" },
];

const Settings = () => {
  const dispatch = useDispatch();

  const [settings, setSettings] = useState(DEFAULT_SETTINGS);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  // Load settings from backend
  useEffect(() => {
    const loadSettings = async () => {
      try {
        setLoading(true);

        const data = await getSettings();

        setSettings({
          ...DEFAULT_SETTINGS,
          ...data,
          enableTwoFactor: false,
          sessionTimeout: String(data.sessionTimeout),
          maxLoginAttempts: String(data.maxLoginAttempts),
          passwordMinLength: String(data.passwordMinLength),
          logRetention: String(data.logRetention),
        });
      } catch (error) {
        dispatch(
          showNotification({
            message:
              error.response?.data?.detail ||
              "Failed to load system settings.",
            type: "error",
            category: "system",
          }),
        );
      } finally {
        setLoading(false);
      }
    };

    loadSettings();
  }, [dispatch]);

  const updateSetting = (name, value) => {
    setSettings((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    updateSetting(name, value);
  };

  const handleCheckboxChange = (e) => {
    const { name, checked } = e.target;
    updateSetting(name, checked);
  };

  // Save settings to backend
  const handleSave = async (e) => {
    e.preventDefault();

    try {
      setSaving(true);

      const updatedSettings = await updateSettings({
        ...settings,
        enableTwoFactor: false,
      });

      setSettings({
        ...DEFAULT_SETTINGS,
        ...updatedSettings,
        enableTwoFactor: false,
        sessionTimeout: String(updatedSettings.sessionTimeout),
        maxLoginAttempts: String(updatedSettings.maxLoginAttempts),
        passwordMinLength: String(updatedSettings.passwordMinLength),
        logRetention: String(updatedSettings.logRetention),
      });

      // Notify the global Notification component to refresh preferences.
      window.dispatchEvent(
        new Event("notification-preferences-updated"),
      );

      dispatch(
        showNotification({
          message: "System settings saved successfully.",
          type: "success",
          category: "system",
        }),
      );
    } catch (error) {
      dispatch(
        showNotification({
          message:
            error.response?.data?.detail ||
            "Failed to save system settings.",
          type: "error",
          category: "system",
        }),
      );
    } finally {
      setSaving(false);
    }
  };

  // Reset settings to defaults
  const handleReset = () => {
    setSettings({ ...DEFAULT_SETTINGS });

    dispatch(
      showNotification({
        message:
          "Default values restored. Click Save Settings to apply them.",
        type: "info",
        category: "system",
      }),
    );
  };

  if (loading) {
    return (
      <div className="flex min-h-[300px] items-center justify-center">
        <Loader />
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSave}
      className="space-y-6 sm:space-y-8"
    >
      {/* General Settings */}
      <Card
        title="General Settings"
        description="Configure basic platform information and preferences."
      >
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <Input
            label="Platform Name"
            name="platformName"
            value={settings.platformName}
            onChange={handleInputChange}
            placeholder="Enter platform name"
          />

          <Input
            label="Organization Name"
            name="organizationName"
            value={settings.organizationName}
            onChange={handleInputChange}
            placeholder="Enter organization name"
          />

          <Select
            label="Timezone"
            name="timezone"
            value={settings.timezone}
            onChange={(value) => updateSetting("timezone", value)}
            options={timezoneOptions}
            placeholder="Select timezone"
          />
        </div>
      </Card>

      {/* Security Settings */}
      <Card
        title="Security Settings"
        description="Configure authentication and account security policies."
      >
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          <Input
            label="Session Timeout (minutes)"
            name="sessionTimeout"
            type="number"
            min="5"
            max="1440"
            value={settings.sessionTimeout}
            onChange={handleInputChange}
          />

          <Input
            label="Maximum Login Attempts"
            name="maxLoginAttempts"
            type="number"
            min="1"
            max="20"
            value={settings.maxLoginAttempts}
            onChange={handleInputChange}
          />

          <Input
            label="Minimum Password Length"
            name="passwordMinLength"
            type="number"
            min="8"
            max="32"
            value={settings.passwordMinLength}
            onChange={handleInputChange}
          />
        </div>

        <div className="mt-6 space-y-4 border-t border-border pt-5">
          <Checkbox
            name="requireStrongPassword"
            checked={settings.requireStrongPassword}
            onChange={handleCheckboxChange}
            label="Enforce Strong Passwords"
            description="Require users to follow the configured password complexity policy."
          />

          <Checkbox
            name="enableTwoFactor"
            checked={false}
            disabled
            label="Enable Two-Factor Authentication"
            description="Two-factor authentication is not currently implemented."
          />
        </div>
      </Card>

      {/* Notification Settings */}
      <Card
        title="Notification Settings"
        description="Choose which system events should generate notifications."
      >
        <div className="space-y-5">
          <Checkbox
            name="securityAlerts"
            checked={settings.securityAlerts}
            onChange={handleCheckboxChange}
            label="Security Alerts"
            description="Receive notifications about suspicious activity and potential threats."
          />

          <Checkbox
            name="accessRequestAlerts"
            checked={settings.accessRequestAlerts}
            onChange={handleCheckboxChange}
            label="Access Request Notifications"
            description="Receive notifications when users submit application access requests."
          />

          <Checkbox
            name="systemNotifications"
            checked={settings.systemNotifications}
            onChange={handleCheckboxChange}
            label="System Notifications"
            description="Receive general system and administrative notifications."
          />
        </div>
      </Card>

      {/* System Preferences */}
      <Card
        title="System Preferences"
        description="Manage system availability and log retention preferences."
      >
        <div className="space-y-5">
          <Checkbox
            name="maintenanceMode"
            checked={settings.maintenanceMode}
            onChange={handleCheckboxChange}
            label="Maintenance Mode"
            description="Restrict normal application access while allowing administrators to continue working."
          />

          <div className="max-w-md">
            <Select
              label="Log Retention Period"
              name="logRetention"
              value={settings.logRetention}
              onChange={(value) => updateSetting("logRetention", value)}
              options={retentionOptions}
              placeholder="Select retention period"
            />

            <p className="mt-2 text-caption text-muted">
              Defines how long security logs are retained before cleanup.
            </p>
          </div>
        </div>
      </Card>

      {/* Actions */}
      <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:justify-end">
        <Button
          type="button"
          variant="outline"
          onClick={handleReset}
          disabled={saving}
          display="flex items-center gap-2"
        >
          <RotateCcw size={16} />
          Reset Defaults
        </Button>

        <Button
          type="submit"
          disabled={saving}
          loading={saving}
          display="flex items-center gap-2"
        >
          <Save size={16} />
          Save Settings
        </Button>
      </div>
    </form>
  );
};

export default Settings;
