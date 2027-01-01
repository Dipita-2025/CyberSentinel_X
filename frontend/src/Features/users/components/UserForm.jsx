import { useEffect, useState } from "react";
import { Input, Select, Button, Checkbox } from "../../../components/ui";
import roleService from "../../../services/roleService";

const ROLES = [
  { label: "Employee", value: "employee" },
  { label: "User", value: "user" },
  { label: "Security Analyst", value: "security_analyst" },
  { label: "Developer", value: "developer" },
  { label: "Admin", value: "admin" },
];

const AGENT_DEVICE_ID = "CYBER-DEVICE-001";

const getInputValue = (value) => (value?.target ? value.target.value : value);

const UserForm = ({
  onSubmit,
  loading = false,
  applications = [],
  applicationsLoading = false,
}) => {
  const [formData, setFormData] = useState({
    username: "",
    full_name: "",
    email: "",
    phone: "",
    department: "",
    role: "employee",
  });

  const [roleApplications, setRoleApplications] = useState([]);
  const [additionalApplications, setAdditionalApplications] = useState([]);
  const [permissionsLoading, setPermissionsLoading] = useState(true);
  const [permissionsError, setPermissionsError] = useState("");

  useEffect(() => {
    let cancelled = false;

    const loadRolePermissions = async () => {
      setPermissionsLoading(true);
      setPermissionsError("");
      setRoleApplications([]);
      setAdditionalApplications([]);

      try {
        const response = await roleService.getRolePermissions(formData.role);

        const permissions = Array.isArray(response?.permissions)
          ? response.permissions
          : [];

        const inheritedApplications = permissions
          .filter(
            (permission) =>
              permission.can_access === 1 || permission.can_access === true,
          )
          .map((permission) => permission.app_name)
          .filter(Boolean);

        if (!cancelled) {
          setRoleApplications([...new Set(inheritedApplications)]);
        }
      } catch (error) {
        if (!cancelled) {
          setPermissionsError(
            error?.response?.data?.detail || "Unable to load role permissions.",
          );
        }
      } finally {
        if (!cancelled) {
          setPermissionsLoading(false);
        }
      }
    };

    loadRolePermissions();

    return () => {
      cancelled = true;
    };
  }, [formData.role]);

  const handleChange = (name, value) => {
    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleApplicationChange = (applicationName, checked) => {
    setAdditionalApplications((previous) =>
      checked
        ? [...new Set([...previous, applicationName])]
        : previous.filter((name) => name !== applicationName),
    );
  };

  const availableApplications = applications.filter(
    (application) => !roleApplications.includes(application.app_name),
  );

  const handleSubmit = (event) => {
    event.preventDefault();

    if (permissionsLoading || permissionsError) return;

    onSubmit({
      username: formData.username.trim(),
      full_name: formData.full_name.trim(),
      email: formData.email.trim(),
      phone: formData.phone.trim() || null,
      department: formData.department.trim() || null,
      role: formData.role,
      applications: additionalApplications,
      agent_device_id: AGENT_DEVICE_ID,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <Input
          label="Username"
          value={formData.username}
          onChange={(value) => handleChange("username", getInputValue(value))}
          placeholder="Enter username"
          required
        />

        <Input
          label="Full Name"
          value={formData.full_name}
          onChange={(value) => handleChange("full_name", getInputValue(value))}
          placeholder="Enter full name"
          required
        />

        <Input
          label="Email Address"
          type="email"
          value={formData.email}
          onChange={(value) => handleChange("email", getInputValue(value))}
          placeholder="Enter email address"
          required
        />

        <Input
          label="Phone Number"
          value={formData.phone}
          onChange={(value) => handleChange("phone", getInputValue(value))}
          placeholder="Optional"
        />

        <Input
          label="Department"
          value={formData.department}
          onChange={(value) => handleChange("department", getInputValue(value))}
          placeholder="Enter department"
        />

        <Select
          label="Role"
          value={formData.role}
          onChange={(value) => handleChange("role", value)}
          options={ROLES}
        />
      </div>

      {/* Existing endpoint agent */}
      <div className="border-t border-slate-700 pt-5">
        <h3 className="text-base font-semibold text-white mb-2">
          Endpoint Agent Association
        </h3>

        <p className="text-sm text-slate-400">
          The user will be associated with the existing registered endpoint
          agent.
        </p>

        <div className="mt-3 rounded-lg border border-slate-700 bg-slate-800/50 p-3">
          <p className="text-sm text-slate-300">Agent Device ID</p>
          <p className="text-sm font-mono text-emerald-400 mt-1">
            {AGENT_DEVICE_ID}
          </p>
        </div>
      </div>

      {/* Application access */}
      <div className="border-t border-slate-700 pt-5">
        <h3 className="text-base font-semibold text-white mb-2">
          Application Access
        </h3>

        <p className="text-sm text-slate-400 mb-4">
          Role applications are inherited automatically. Additional applications
          grant extended access to this user only.
        </p>

        {applicationsLoading || permissionsLoading ? (
          <p className="text-sm text-slate-400">
            Loading application permissions...
          </p>
        ) : permissionsError ? (
          <p className="text-sm text-red-400">{permissionsError}</p>
        ) : (
          <div className="space-y-5">
            <div>
              <h4 className="text-sm font-medium text-emerald-400 mb-3">
                Inherited Role Applications
              </h4>

              {roleApplications.length === 0 ? (
                <p className="text-sm text-slate-400">
                  No applications assigned to this role.
                </p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {roleApplications.map((appName) => (
                    <div
                      key={appName}
                      className="flex items-center gap-2 text-sm text-slate-300"
                    >
                      <span className="text-emerald-400">✓</span>
                      {appName}
                      <span className="text-xs text-emerald-400 ml-auto">
                        Role access
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="border-t border-slate-700 pt-4">
              <h4 className="text-sm font-medium text-blue-400 mb-3">
                Additional User-Specific Access
              </h4>

              {availableApplications.length === 0 ? (
                <p className="text-sm text-slate-400">
                  No additional applications available.
                </p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {availableApplications.map((application) => {
                    const appName = application.app_name;

                    return (
                      <Checkbox
                        key={appName}
                        label={appName}
                        checked={additionalApplications.includes(appName)}
                        onChange={(checked) =>
                          handleApplicationChange(appName, checked)
                        }
                      />
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="flex justify-end pt-4">
        <Button
          type="submit"
          disabled={
            loading ||
            applicationsLoading ||
            permissionsLoading ||
            Boolean(permissionsError)
          }
        >
          {loading ? "Creating User..." : "Create User"}
        </Button>
      </div>
    </form>
  );
};

export default UserForm;
