
import { useCallback, useEffect, useMemo, useState } from "react";
import { useDispatch } from "react-redux";

import { Button } from "../../components/ui";
import { AccessLogTable } from "../../features/access-logs/components";

import { showNotification } from "../../Store/Slice/notificationSlice";
import { setLastUpdated } from "../../Store/Slice/analyticsSlice";

import { logService } from "../../services";

import { RefreshCw, Search, ClipboardList } from "lucide-react";

const AnalystReviews = () => {
  const dispatch = useDispatch();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");

  const fetchReviewRequests = useCallback(
    async (isRefresh = false) => {
      try {
        if (isRefresh) {
          setRefreshing(true);
        } else {
          setLoading(true);
        }

        const response = await logService.getLogs();

        const allLogs = Array.isArray(response)
          ? response
          : response?.logs || [];

        const reviewLogs = allLogs.filter(
          (log) =>
            String(log.decision || "").toUpperCase() === "REVIEW"
        );

        setLogs(reviewLogs);
        dispatch(setLastUpdated(new Date().toISOString()));
      } catch (error) {
        console.error("Failed to fetch review requests:", error);

        dispatch(
          showNotification({
            type: "error",
            message:
              error.response?.data?.detail ||
              "Failed to load review requests.",
          })
        );
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [dispatch]
  );

  useEffect(() => {
    fetchReviewRequests();
  }, [fetchReviewRequests]);

  const filteredLogs = useMemo(() => {
    const query = searchTerm.trim().toLowerCase();

    if (!query) return logs;

    return logs.filter((log) => {
      const searchableFields = [
        log.username,
        log.device,
        log.ip_address,
        log.app_name,
        log.application,
        log.prediction,
        log.decision,
      ];

      return searchableFields.some((field) =>
        String(field ?? "").toLowerCase().includes(query)
      );
    });
  }, [logs, searchTerm]);

  return (
    <div className="space-y-6">
      {/* Page introduction */}
      <div>
        <h2 className="text-xl font-semibold text-primary-text">
          Review Requests
        </h2>

        <p className="mt-1 text-sm text-muted">
          Monitor access requests that require security analyst review.
        </p>
      </div>

      {/* Review statistics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="card-base flex items-center gap-4 p-5">
          <div className="rounded-xl bg-review-bg p-3">
            <ClipboardList className="h-6 w-6 text-review" />
          </div>

          <div>
            <p className="text-sm text-muted">
              Total Review Requests
            </p>

            <p className="mt-1 text-2xl font-semibold text-primary-text">
              {loading ? "—" : logs.length}
            </p>
          </div>
        </div>

        <div className="card-base flex items-center gap-4 p-5">
          <div className="rounded-xl bg-elevated p-3">
            <Search className="h-6 w-6 text-accent" />
          </div>

          <div>
            <p className="text-sm text-muted">
              Matching Requests
            </p>

            <p className="mt-1 text-2xl font-semibold text-primary-text">
              {loading ? "—" : filteredLogs.length}
            </p>
          </div>
        </div>
      </div>

      {/* Search and refresh */}
      <div className="card-base flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative w-full sm:max-w-md">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />

          <input
            type="text"
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
            placeholder="Search username, device, IP..."
            className="input-base w-full pl-10"
          />
        </div>

        <Button
          onClick={() => fetchReviewRequests(true)}
          disabled={loading || refreshing}
          variant="secondary"
        >
          <RefreshCw
            className={`mr-2 h-4 w-4 ${
              refreshing ? "animate-spin" : ""
            }`}
          />
          Refresh
        </Button>
      </div>

      {/* Review requests table */}
      <AccessLogTable
        logs={filteredLogs}
        loading={loading}
        showUsername={true}
        title="Pending Security Reviews"
        description="Access attempts classified as REVIEW by the CyberSentinel trust assessment engine."
      />
    </div>
  );
};

export default AnalystReviews;
