
import { useCallback, useEffect, useState } from "react";
import { useSelector } from "react-redux";
import { useNavigate } from "react-router-dom";
import {
  AppWindow,
  ArrowRight,
  Send,
  ShieldCheck,
} from "lucide-react";

import { authService } from "../../services";
import { Button } from "../../components/ui";

const EmployeeOverview = () => {
  const navigate = useNavigate();
  const user = useSelector((state) => state.auth.user);

  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchDashboardData = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const data = await authService.getMyApplications();
      setDashboardData(data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to load employee dashboard.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboardData();
  }, [fetchDashboardData]);

  const applications = dashboardData?.applications || [];
  const totalApplications = applications.length;

  if (loading) {
    return (
      <div className="card-base flex items-center gap-3 p-6">
        <div className="h-5 w-5 animate-spin rounded-full border-2 border-accent border-t-transparent" />
        <p className="text-sm text-muted">
          Loading your dashboard...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card-base space-y-4 p-6">
        <p className="text-sm text-blocked">{error}</p>
        <Button variant="secondary" onClick={fetchDashboardData}>
          Try Again
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Welcome Section */}
      <div>
        <h2 className="text-head-sec text-primary-text">
          Welcome back, {user?.username || dashboardData?.username || "Employee"}!
        </h2>
        <p className="mt-1 text-sm text-muted">
          Here's an overview of your application access.
        </p>
      </div>

      {/* Application Statistics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="card-base flex items-center gap-4 p-5">
          <div className="rounded-xl bg-accent/10 p-3 text-accent">
            <AppWindow size={24} />
          </div>

          <div>
            <p className="text-sm text-muted">
              Accessible Applications
            </p>
            <h3 className="mt-1 text-2xl font-bold text-primary-text">
              {totalApplications}
            </h3>
          </div>
        </div>

        <div className="card-base flex items-center gap-4 p-5">
          <div className="rounded-xl bg-allow-bg p-3 text-allow">
            <ShieldCheck size={24} />
          </div>

          <div>
            <p className="text-sm text-muted">
              Account Role
            </p>
            <h3 className="mt-1 text-lg font-semibold capitalize text-primary-text">
              {user?.role || dashboardData?.role || "Employee"}
            </h3>
          </div>
        </div>
      </div>

      {/* Assigned Applications */}
      <div className="card-base p-5">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-head-sec text-primary-text">
              Your Applications
            </h2>
            <p className="mt-1 text-sm text-muted">
              Applications currently accessible to your account.
            </p>
          </div>

          <Button
            variant="secondary"
            onClick={() => navigate("/employee/applications")}
          >
            View All
            <ArrowRight size={16} />
          </Button>
        </div>

        {applications.length > 0 ? (
          <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {applications.map((app, index) => (
              <div
                key={`${app}-${index}`}
                className="flex items-center gap-3 rounded-xl border border-border bg-elevated p-4"
              >
                <div className="rounded-lg bg-accent/10 p-2.5 text-accent">
                  <AppWindow size={20} />
                </div>

                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-primary-text">
                    {app}
                  </p>
                  <p className="mt-1 text-xs text-allow">
                    Accessible
                  </p>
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
            <p className="mt-3 text-sm font-medium text-primary-text">
              No applications assigned
            </p>
            <p className="mt-1 text-xs text-muted">
              You currently don't have access to any applications.
            </p>
          </div>
        )}
      </div>

      {/* Request Access */}
      <div className="card-base flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-head-sec text-primary-text">
            Need additional access?
          </h2>
          <p className="mt-1 text-sm text-muted">
            Request access to another organizational application.
          </p>
        </div>

        <Button
          variant="primary"
          onClick={() => navigate("/employee/request-access")}
        >
          <Send size={17} />
          Request Access
        </Button>
      </div>
    </div>
  );
};

export default EmployeeOverview;
