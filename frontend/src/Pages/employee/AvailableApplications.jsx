
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AppWindow,
  ArrowRight,
  ShieldCheck,
} from "lucide-react";

import { authService } from "../../services";
import { Button } from "../../components/ui";

const AvailableApplications = () => {
  const navigate = useNavigate();

  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchApplications = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const data = await authService.getMyApplications();
      setApplications(data.applications || []);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to load available applications.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchApplications();
  }, [fetchApplications]);

  if (loading) {
    return (
      <div className="card-base flex items-center gap-3 p-6">
        <div className="h-5 w-5 animate-spin rounded-full border-2 border-accent border-t-transparent" />
        <p className="text-sm text-muted">
          Loading applications...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card-base space-y-4 p-6">
        <p className="text-sm text-blocked">{error}</p>
        <Button variant="secondary" onClick={fetchApplications}>
          Try Again
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Application Summary */}
      <div className="card-base flex items-center gap-4 p-5">
        <div className="rounded-xl bg-accent/10 p-3 text-accent">
          <AppWindow size={25} />
        </div>

        <div>
          <p className="text-sm text-muted">
            Accessible Applications
          </p>
          <h2 className="mt-1 text-2xl font-bold text-primary-text">
            {applications.length}
          </h2>
        </div>
      </div>

      {/* Applications */}
      <div className="card-base p-5">
        <div>
          <h2 className="text-head-sec text-primary-text">
            Your Applications
          </h2>
          <p className="mt-1 text-sm text-muted">
            Organizational applications currently assigned to your account.
          </p>
        </div>

        {applications.length > 0 ? (
          <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {applications.map((app, index) => (
              <div
                key={`${app}-${index}`}
                className="flex items-start gap-3 rounded-xl border border-border bg-elevated p-4 transition-colors hover:border-accent/50"
              >
                <div className="shrink-0 rounded-lg bg-accent/10 p-3 text-accent">
                  <AppWindow size={22} />
                </div>

                <div className="min-w-0 flex-1">
                  <h3 className="wrap-break-word text-sm font-semibold text-primary-text">
                    {app}
                  </h3>

                  <div className="mt-3 flex items-center gap-2">
                    <ShieldCheck size={15} className="text-allow" />
                    <span className="text-xs text-allow">
                      Access Granted
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="mt-5 rounded-xl border border-dashed border-border p-8 text-center">
            <AppWindow
              size={32}
              className="mx-auto text-muted"
            />
            <h3 className="mt-3 text-sm font-medium text-primary-text">
              No applications available
            </h3>
            <p className="mt-1 text-sm text-muted">
              You don't currently have access to any applications.
            </p>

            <Button
              className="mt-4"
              variant="primary"
              onClick={() => navigate("/employee/request-access")}
            >
              Request Access
              <ArrowRight size={16} />
            </Button>
          </div>
        )}
      </div>
    </div>
  );
};

export default AvailableApplications;
