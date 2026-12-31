import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import {
  AppWindow,
  ArrowRight,
  LoaderCircle,
  ShieldCheck,
  UserCog,
} from "lucide-react";

import { authService, roleService } from "../../services";
import { showNotification } from "../../Store/Slice/notificationSlice";
import { Button, Select, Textarea } from "../../components/ui";

const RequestAccess = () => {
  const dispatch = useDispatch();

  const [requestType, setRequestType] = useState("application");

  const [applications, setApplications] = useState([]);
  const [roles, setRoles] = useState([]);

  const [selectedApplication, setSelectedApplication] = useState("");
  const [selectedRole, setSelectedRole] = useState("");
  const [reason, setReason] = useState("");

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const fetchRequestOptions = async () => {
      try {
        const [applicationData, roleData] = await Promise.all([
          authService.getRequestableApplications(),
          roleService.getRequestableRoles(),
        ]);

        const availableApplications = Array.isArray(
          applicationData.applications,
        )
          ? applicationData.applications
          : [];

        setApplications(
          availableApplications
            .map((application) =>
              typeof application === "string"
                ? application
                : application.app_name || application.name,
            )
            .filter(Boolean),
        );

        const availableRoles = Array.isArray(roleData)
          ? roleData
          : roleData.roles || [];

        setRoles(
          availableRoles
            .map((role) =>
              typeof role === "string" ? role : role.role_name || role.name,
            )
            .filter(Boolean)
            .filter((role) => role.toLowerCase() !== "admin"),
        );
      } catch (error) {
        dispatch(
          showNotification({
            message:
              error.response?.data?.detail || "Failed to load request options.",
            type: "error",
          }),
        );
      } finally {
        setLoading(false);
      }
    };

    fetchRequestOptions();
  }, [dispatch]);

  const handleSubmit = async () => {
    if (requestType === "application" && !selectedApplication) {
      dispatch(
        showNotification({
          message: "Please select an application.",
          type: "error",
        }),
      );
      return;
    }

    if (requestType === "role" && !selectedRole) {
      dispatch(
        showNotification({
          message: "Please select a role.",
          type: "error",
        }),
      );
      return;
    }

    if (reason.trim().length < 5) {
      dispatch(
        showNotification({
          message: "Please provide a reason of at least 5 characters.",
          type: "error",
        }),
      );
      return;
    }

    setSubmitting(true);

    try {
      if (requestType === "application") {
        await authService.requestApplicationAccess({
          app_name: selectedApplication,
          reason: reason.trim(),
        });
      } else {
        await roleService.requestRoleChange({
          requested_role: selectedRole,
          reason: reason.trim(),
        });
      }

      dispatch(
        showNotification({
          message:
            requestType === "application"
              ? "Application access request submitted successfully."
              : "Role change request submitted successfully.",
          type: "success",
        }),
      );

      setSelectedApplication("");
      setSelectedRole("");
      setReason("");
    } catch (error) {
      dispatch(
        showNotification({
          message:
            error.response?.data?.detail || "Failed to submit your request.",
          type: "error",
        }),
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleRequestTypeChange = (type) => {
    if (submitting) return;

    setRequestType(type);
    setSelectedApplication("");
    setSelectedRole("");
    setReason("");
  };

  const roleOptions = roles.map((role) => ({
    value: role,
    label: role
      .replaceAll("_", " ")
      .replace(/\b\w/g, (char) => char.toUpperCase()),
  }));

  const applicationOptions = applications.map((application) => ({
    value: application,
    label: application,
  }));

  return (
    <div className="space-y-6">
      {/* Request Type Selection */}
      <section className="card-base max-w-2xl space-y-5 p-5 sm:p-6">
        <div>
          <h2 className="text-head-sec text-primary-text">
            Select Request Type
          </h2>

          <p className="mt-1 text-caption text-muted">
            Choose what you want to request.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <button
            type="button"
            onClick={() => handleRequestTypeChange("application")}
            disabled={submitting}
            aria-pressed={requestType === "application"}
            className={`flex items-center gap-3 rounded-xl border p-4 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${
              requestType === "application"
                ? "border-accent bg-accent/10"
                : "border-border bg-elevated hover:border-accent/50"
            }`}
          >
            <AppWindow size={22} className="shrink-0 text-accent" />

            <div>
              <p className="text-sm font-semibold text-primary-text">
                Application Access
              </p>

              <p className="text-xs text-muted">
                Request access to an application
              </p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => handleRequestTypeChange("role")}
            disabled={submitting}
            aria-pressed={requestType === "role"}
            className={`flex items-center gap-3 rounded-xl border p-4 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${
              requestType === "role"
                ? "border-accent bg-accent/10"
                : "border-border bg-elevated hover:border-accent/50"
            }`}
          >
            <UserCog size={22} className="shrink-0 text-accent" />

            <div>
              <p className="text-sm font-semibold text-primary-text">
                Role Change
              </p>

              <p className="text-xs text-muted">
                Request a different system role
              </p>
            </div>
          </button>
        </div>
      </section>

      {/* Request Form */}
      <section className="card-base max-w-2xl space-y-5 p-5 sm:p-6">
        <div className="flex items-center gap-3">
          <div className="flex size-11 items-center justify-center rounded-xl bg-accent/10 text-accent">
            {requestType === "application" ? (
              <AppWindow size={22} />
            ) : (
              <ShieldCheck size={22} />
            )}
          </div>

          <div>
            <h2 className="text-head-sec text-primary-text">
              {requestType === "application"
                ? "Application Access Request"
                : "Role Change Request"}
            </h2>

            <p className="text-caption text-muted">
              Your request will be reviewed by an administrator.
            </p>
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-2 py-8 text-muted">
            <LoaderCircle size={20} className="animate-spin" />
            <span className="text-sm">Loading request options...</span>
          </div>
        ) : (
          <>
            {requestType === "application" ? (
              <>
                {applicationOptions.length > 0 ? (
                  <Select
                    label="Application"
                    name="application"
                    value={selectedApplication}
                    onChange={setSelectedApplication}
                    placeholder="Select an application"
                    options={applicationOptions}
                  />
                ) : (
                  <p className="rounded-lg border border-border bg-elevated p-3 text-sm text-muted">
                    No additional applications are currently available to
                    request.
                  </p>
                )}
              </>
            ) : (
              <>
                {roleOptions.length > 0 ? (
                  <Select
                    label="Requested Role"
                    name="requestedRole"
                    value={selectedRole}
                    onChange={setSelectedRole}
                    placeholder="Select a role"
                    options={roleOptions}
                  />
                ) : (
                  <p className="rounded-lg border border-border bg-elevated p-3 text-sm text-muted">
                    No additional roles are currently available to request.
                  </p>
                )}
              </>
            )}

            <Textarea
              label="Reason for Request"
              name="reason"
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              placeholder="Explain why you need this access or role change..."
              rows={4}
              required
            />

            <div className="flex justify-end">
              <Button
                variant="primary"
                onClick={handleSubmit}
                disabled={
                  submitting ||
                  loading ||
                  (requestType === "application" &&
                    applicationOptions.length === 0) ||
                  (requestType === "role" && roleOptions.length === 0)
                }
              >
                {submitting ? (
                  <>
                    <LoaderCircle size={17} className="animate-spin" />
                    Submitting...
                  </>
                ) : (
                  <>
                    Submit Request
                    <ArrowRight size={17} />
                  </>
                )}
              </Button>
            </div>
          </>
        )}
      </section>
    </div>
  );
};

export default RequestAccess;
