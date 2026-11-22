import { useState } from "react";
import { useDispatch } from "react-redux";
import { AppWindow, ShieldCheck, FileText, Send } from "lucide-react";

import { showNotification } from "../../Store/Slice/notificationSlice";
import { Button, Select, Textarea } from "../../components/ui";

const ACCESS_SCOPE_OPTIONS = [
  { value: "read", label: "Read Only" },
  { value: "write", label: "Read and Write" },
  { value: "maintain", label: "Maintain Repository" },
];

const DeveloperRequestAccess = () => {
  const dispatch = useDispatch();

  const [formData, setFormData] = useState({
    application: "",
    accessScope: "",
    justification: "",
  });

  const [submitting, setSubmitting] = useState(false);

  const handleChange = (field, value) => {
    setFormData((previous) => ({
      ...previous,
      [field]: value,
    }));
  };

  const handleSubmit = (event) => {
    event.preventDefault();

    if (
      !formData.application ||
      !formData.accessScope ||
      !formData.justification.trim()
    ) {
      dispatch(
        showNotification({
          message: "Please complete all required fields.",
          type: "error",
        }),
      );
      return;
    }

    // TODO: Connect this form to the access-request API.
    dispatch(
      showNotification({
        message: "Access request API integration is not configured yet.",
        type: "error",
      }),
    );
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-head-page text-primary-text">
          Request Repository Access
        </h1>

        <p className="mt-1 text-sm text-muted">
          Submit a request for access to development applications and
          source-code resources.
        </p>
      </div>

      {/* Information Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="card-base flex items-center gap-3 p-4">
          <div className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
            <AppWindow size={21} />
          </div>

          <div>
            <h3 className="text-sm font-semibold text-primary-text">
              Application Access
            </h3>
            <p className="mt-1 text-xs text-muted">
              Specify which application you need.
            </p>
          </div>
        </div>

        <div className="card-base flex items-center gap-3 p-4">
          <div className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
            <ShieldCheck size={21} />
          </div>

          <div>
            <h3 className="text-sm font-semibold text-primary-text">
              Controlled Access
            </h3>
            <p className="mt-1 text-xs text-muted">
              Access remains subject to authorization.
            </p>
          </div>
        </div>
      </div>

      {/* Request Form */}
      <section className="card-base max-w-3xl space-y-6 p-5 sm:p-6">
        <div>
          <h2 className="text-head-sec text-primary-text">
            Access Request Details
          </h2>

          <p className="mt-1 text-sm text-muted">
            Provide the resource and access level you require.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Application */}
          <div className="space-y-2">
            <label className="text-sm font-medium text-primary-text">
              Application
              <span className="text-blocked"> *</span>
            </label>

            <Select
              name="application"
              value={formData.application}
              onChange={(value) => handleChange("application", value)}
              placeholder="Select an application"
              options={[]}
            />

            <p className="text-xs text-muted">
              Application options will be loaded from the backend.
            </p>
          </div>

          {/* Access Scope */}
          <div className="space-y-2">
            <label className="text-sm font-medium text-primary-text">
              Requested Access Level
              <span className="text-blocked"> *</span>
            </label>

            <Select
              name="accessScope"
              value={formData.accessScope}
              onChange={(value) => handleChange("accessScope", value)}
              placeholder="Select access level"
              options={ACCESS_SCOPE_OPTIONS}
            />
          </div>

          {/* Justification */}
          <div className="space-y-2">
            <label className="flex items-center gap-2 text-sm font-medium text-primary-text">
              <FileText size={16} className="text-accent-light" />
              Business Justification
              <span className="text-blocked">*</span>
            </label>

            <Textarea
              name="justification"
              value={formData.justification}
              onChange={(value) => handleChange("justification", value)}
              placeholder="Explain why you need this access and what development work requires it..."
              rows={5}
            />

            <p className="text-xs text-muted">
              Explain the purpose of your access request.
            </p>
          </div>

          {/* Submit */}
          <div className="flex justify-end border-t border-border pt-5">
            <Button type="submit" variant="primary" disabled={submitting}>
              <Send size={16} />
              Submit Request
            </Button>
          </div>
        </form>
      </section>
    </div>
  );
};

export default DeveloperRequestAccess;
