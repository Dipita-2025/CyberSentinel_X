import { useEffect, useState } from "react";
import { useSelector } from "react-redux";
import { useNavigate } from "react-router-dom";

import {
  AppWindow,
  CheckCircle,
  XCircle,
  History,
  ArrowRight,
  Code2,
} from "lucide-react";

import { authService, logService } from "../../services";

import { StatCard, Button, EmptyState } from "../../components/ui";
import { DataTable } from "../../components/tables";

import { showNotification } from "../../Store/Slice/notificationSlice";
import { useDispatch } from "react-redux";

const DeveloperOverview = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();

  const user = useSelector((state) => state.auth.user);

  const [applications, setApplications] = useState([]);
  const [logs, setLogs] = useState([]);

  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        setLoading(true);

        const [applicationData, historyData] = await Promise.all([
          authService.getMyApplications(),
          logService.getMyAccessHistory(),
        ]);

        setApplications(applicationData.applications || []);
        setLogs(historyData.logs || []);
      } catch (error) {
        dispatch(
          showNotification({
            message:
              error.response?.data?.detail ||
              "Unable to load developer dashboard.",
            type: "error",
          }),
        );
      } finally {
        setLoading(false);
      }
    };

    fetchDashboardData();
  }, [dispatch]);

  const totalRequests = logs.length;

  const allowedRequests = logs.filter((log) => log.decision === "ALLOW").length;

  const blockedRequests = logs.filter((log) => log.decision === "BLOCK").length;

  const reviewRequests = logs.filter((log) => log.decision === "REVIEW").length;

  const columns = [
    {
      key: "device",
      label: "Device",
      sortable: true,
      render: (value) => value || "Unknown",
    },
    {
      key: "trust_score",
      label: "Trust Score",
      sortable: true,
      render: (value) => (value != null ? Number(value).toFixed(2) : "—"),
    },
    {
      key: "ml_risk",
      label: "ML Risk",
      sortable: true,
      render: (value) => (value != null ? `${Number(value).toFixed(2)}%` : "—"),
    },
    {
      key: "decision",
      label: "Decision",
      sortable: true,
      render: (value) => {
        const styles = {
          ALLOW: "bg-allow-bg text-allow",
          REVIEW: "bg-review-bg text-review",
          BLOCK: "bg-blocked-bg text-blocked",
        };

        return (
          <span
            className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold ${
              styles[value] || "bg-elevated text-muted"
            }`}
          >
            {value || "Unknown"}
          </span>
        );
      },
    },
    {
      key: "created_at",
      label: "Timestamp",
      sortable: true,
      render: (value) => (value ? new Date(value).toLocaleString() : "—"),
    },
  ];

  if (loading) {
    return (
      <div className="flex items-center justify-center py-16 text-muted">
        Loading developer dashboard...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Dashboard Header */}
      <div>
        <h1 className="text-head-page text-primary-text">
          Developer Dashboard
        </h1>

        <p className="mt-1 text-sm text-muted">
          Welcome back, {user?.username || "Developer"}. Here's your development
          workspace overview.
        </p>
      </div>

      {/* Statistics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Available Applications"
          value={applications.length}
          description="Applications assigned to you"
          icon={AppWindow}
        />

        <StatCard
          title="Total Access Requests"
          value={totalRequests}
          description="Recorded access attempts"
          icon={History}
        />

        <StatCard
          title="Allowed Requests"
          value={allowedRequests}
          description="Successfully allowed"
          icon={CheckCircle}
        />

        <StatCard
          title="Blocked Requests"
          value={blockedRequests}
          description={`${reviewRequests} pending review decisions`}
          icon={XCircle}
        />
      </div>

      {/* Applications */}
      <section className="card-base min-w-0 p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-head-sec text-primary-text">
              Available Applications
            </h2>

            <p className="mt-1 text-sm text-muted">
              Applications assigned to your developer role.
            </p>
          </div>

          <Button
            variant="outline"
            onClick={() => navigate("/developer/applications")}
          >
            View All
            <ArrowRight size={16} />
          </Button>
        </div>

        {applications.length > 0 ? (
          <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {applications.map((application, index) => (
              <div
                key={`${application}-${index}`}
                className="flex items-center gap-3 rounded-xl border border-border bg-elevated/50 p-4"
              >
                <div className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-accent-light/10 text-accent-light">
                  <AppWindow size={20} />
                </div>

                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-primary-text">
                    {application}
                  </p>

                  <p className="mt-1 text-xs text-allow">Access Available</p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="mt-5">
            <EmptyState
              title="No applications available"
              description="No applications are currently assigned to your developer role."
            />
          </div>
        )}
      </section>

      {/* Recent Access Activity */}
      <section className="card-base min-w-0 p-4 sm:p-5">
        <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-head-sec text-primary-text">
              Recent Access Activity
            </h2>

            <p className="mt-1 text-caption text-muted">
              Your latest access evaluation history.
            </p>
          </div>

          <Button
            variant="outline"
            onClick={() => navigate("/developer/history")}
          >
            View History
            <ArrowRight size={16} />
          </Button>
        </div>

        <DataTable
          columns={columns}
          data={logs.slice(0, 5)}
          loading={false}
          emptyMessage="No access activity recorded yet."
          rowKey="id"
        />
      </section>

      {/* Quick Actions */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <button
          type="button"
          onClick={() => navigate("/developer/applications")}
          className="card-base flex items-center justify-between gap-4 p-5 text-left transition-colors hover:border-accent"
        >
          <div className="flex items-center gap-3">
            <div className="flex size-11 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
              <AppWindow size={21} />
            </div>

            <div>
              <h3 className="text-sm font-semibold text-primary-text">
                Browse Applications
              </h3>

              <p className="mt-1 text-xs text-muted">
                View your available applications.
              </p>
            </div>
          </div>

          <ArrowRight size={18} className="shrink-0 text-muted" />
        </button>

        <button
          type="button"
          onClick={() => navigate("/developer/history")}
          className="card-base flex items-center justify-between gap-4 p-5 text-left transition-colors hover:border-accent"
        >
          <div className="flex items-center gap-3">
            <div className="flex size-11 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
              <History size={21} />
            </div>

            <div>
              <h3 className="text-sm font-semibold text-primary-text">
                Access History
              </h3>

              <p className="mt-1 text-xs text-muted">
                Review your previous access attempts.
              </p>
            </div>
          </div>

          <ArrowRight size={18} className="shrink-0 text-muted" />
        </button>
      </section>
    </div>
  );
};

export default DeveloperOverview;
