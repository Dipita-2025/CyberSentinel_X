
import { useCallback, useEffect, useMemo, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { useNavigate } from "react-router-dom";

import {
  AppWindow,
  CheckCircle,
  XCircle,
  History,
  ArrowRight,
  RefreshCw,
  Clock,
} from "lucide-react";

import { authService, logService } from "../../services";

import { StatCard, Button, EmptyState } from "../../components/ui";
import { DataTable } from "../../components/tables";

import { showNotification } from "../../Store/Slice/notificationSlice";

const DeveloperOverview = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();

  const user = useSelector((state) => state.auth.user);

  const [applications, setApplications] = useState([]);
  const [logs, setLogs] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  // =========================================================
  // FETCH DASHBOARD DATA
  // =========================================================

  const fetchDashboardData = useCallback(
    async (isRefresh = false) => {
      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      const results = await Promise.allSettled([
        authService.getMyApplications(),
        logService.getMyAccessHistory(),
      ]);

      const [applicationResult, historyResult] = results;

      // Applications
      if (applicationResult.status === "fulfilled") {
        setApplications(
          Array.isArray(applicationResult.value?.applications)
            ? applicationResult.value.applications
            : [],
        );
      } else {
        dispatch(
          showNotification({
            message:
              applicationResult.reason?.response?.data?.detail ||
              "Unable to load available applications.",
            type: "error",
          }),
        );
      }

      // Access history
      if (historyResult.status === "fulfilled") {
        setLogs(
          Array.isArray(historyResult.value?.logs)
            ? historyResult.value.logs
            : [],
        );
      } else {
        dispatch(
          showNotification({
            message:
              historyResult.reason?.response?.data?.detail ||
              "Unable to load access history.",
            type: "error",
          }),
        );
      }

      setLoading(false);
      setRefreshing(false);
    },
    [dispatch],
  );

  useEffect(() => {
    fetchDashboardData();
  }, [fetchDashboardData]);

  // =========================================================
  // ACCESS STATISTICS
  // =========================================================

  const statistics = useMemo(() => {
    return {
      total: logs.length,

      allowed: logs.filter(
        (log) => log.decision === "ALLOW",
      ).length,

      blocked: logs.filter(
        (log) => log.decision === "BLOCK",
      ).length,

      review: logs.filter(
        (log) => log.decision === "REVIEW",
      ).length,
    };
  }, [logs]);

  // =========================================================
  // RECENT ACCESS ACTIVITY
  // =========================================================

  const recentLogs = useMemo(() => {
    return [...logs]
      .sort((a, b) => {
        const dateA = new Date(a.created_at || 0).getTime();
        const dateB = new Date(b.created_at || 0).getTime();

        return (
          (Number.isFinite(dateB) ? dateB : 0) -
          (Number.isFinite(dateA) ? dateA : 0)
        );
      })
      .slice(0, 5);
  }, [logs]);

  // =========================================================
  // TABLE COLUMNS
  // =========================================================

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
      render: (value) =>
        value != null ? Number(value).toFixed(2) : "—",
    },
    {
      key: "ml_risk",
      label: "ML Risk",
      sortable: true,
      render: (value) =>
        value != null ? `${Number(value).toFixed(2)}%` : "—",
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
      render: (value) =>
        value ? new Date(value).toLocaleString() : "—",
    },
  ];

  // =========================================================
  // LOADING STATE
  // =========================================================

  if (loading) {
    return (
      <div className="flex items-center justify-center gap-3 py-16 text-muted">
        <RefreshCw size={19} className="animate-spin" />
        <span>Loading developer dashboard...</span>
      </div>
    );
  }

  // =========================================================
  // PAGE
  // =========================================================

  return (
    <div className="space-y-6">

      {/* Dashboard Header */}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-end">
        <Button
          variant="primary"
          loading={refreshing}
          disabled={refreshing}
          onClick={() => fetchDashboardData(true)}
        >
          <RefreshCw size={16} />
          Refresh
        </Button>
      </div>

      {/* Statistics */}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">

        <StatCard
          title="Available Applications"
          value={applications.length}
          description="Applications assigned to you"
          icon={AppWindow}
        />

        <StatCard
          title="Total Access Requests"
          value={statistics.total}
          description="Recorded access attempts"
          icon={History}
        />

        <StatCard
          title="Allowed Requests"
          value={statistics.allowed}
          description="Successfully allowed"
          icon={CheckCircle}
        />

        <StatCard
          title="Blocked Requests"
          value={statistics.blocked}
          description="Access denied"
          icon={XCircle}
        />

        <StatCard
          title="Review Decisions"
          value={statistics.review}
          description="Access attempts requiring additional review"
          icon={Clock}
        />

      </div>

      {/* Available Applications */}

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
            variant="primary"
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

                  <p className="mt-1 text-xs text-allow">
                    Access Available
                  </p>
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
              Your five most recent access evaluation records.
            </p>
          </div>

          <Button
            variant="primary"
            onClick={() => navigate("/developer/history")}
          >
            View History
            <ArrowRight size={16} />
          </Button>

        </div>

        <DataTable
          columns={columns}
          data={recentLogs}
          loading={false}
          emptyMessage="No access activity recorded yet."
          rowKey="id"
        />

      </section>

      {/* Quick Actions */}

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2">

        <Button
          variant="outline"
          className="w-full justify-between p-4!"
          onClick={() => navigate("/developer/applications")}
        >
          <span className="flex items-center gap-3">
            <span className="flex size-11 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
              <AppWindow size={21} />
            </span>

            <span className="text-left">
              <span className="block text-sm font-semibold text-primary-text">
                Browse Applications
              </span>

              <span className="mt-1 block text-xs font-normal text-muted">
                View your available applications.
              </span>
            </span>
          </span>

          <ArrowRight size={18} className="shrink-0 text-muted" />
        </Button>

        <Button
          variant="outline"
          className="w-full justify-between p-4!"
          onClick={() => navigate("/developer/history")}
        >
          <span className="flex items-center gap-3">
            <span className="flex size-11 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
              <History size={21} />
            </span>

            <span className="text-left">
              <span className="block text-sm font-semibold text-primary-text">
                Access History
              </span>

              <span className="mt-1 block text-xs font-normal text-muted">
                Review your previous access attempts.
              </span>
            </span>
          </span>

          <ArrowRight size={18} className="shrink-0 text-muted" />
        </Button>

      </section>

    </div>
  );
};

export default DeveloperOverview;
