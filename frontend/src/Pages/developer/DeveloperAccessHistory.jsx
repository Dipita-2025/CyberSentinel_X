import { useEffect, useMemo, useState } from "react";
import { useDispatch } from "react-redux";

import { logService } from "../../services";

import {
  AccessLogStats,
  AccessLogFilters,
  AccessLogTable,
} from "../../features/access-logs/components";

import { showNotification } from "../../Store/Slice/notificationSlice";

const DeveloperAccessHistory = () => {
  const dispatch = useDispatch();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [decision, setDecision] = useState("ALL");

  useEffect(() => {
    const fetchAccessHistory = async () => {
      try {
        setLoading(true);

        const data = await logService.getMyAccessHistory();

        setLogs(data.logs || []);
      } catch (error) {
        dispatch(
          showNotification({
            message:
              error.response?.data?.detail ||
              "Failed to load developer access history.",
            type: "error",
          }),
        );
      } finally {
        setLoading(false);
      }
    };

    fetchAccessHistory();
  }, [dispatch]);

  const filteredLogs = useMemo(() => {
    return logs.filter((log) => {
      const matchesSearch = (log.device || "")
        .toLowerCase()
        .includes(search.toLowerCase());

      const matchesDecision = decision === "ALL" || log.decision === decision;

      return matchesSearch && matchesDecision;
    });
  }, [logs, search, decision]);

  const handleClearFilters = () => {
    setSearch("");
    setDecision("ALL");
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-head-page text-primary-text">
          Developer Access History
        </h1>

        <p className="mt-1 text-sm text-muted">
          Track and review your previous application access attempts.
        </p>
      </div>

      {/* Statistics */}
      <AccessLogStats logs={logs} />

      {/* Filters */}
      <AccessLogFilters
        search={search}
        onSearchChange={setSearch}
        decision={decision}
        onDecisionChange={setDecision}
        onClear={handleClearFilters}
      />

      {/* Access History Table */}
      <AccessLogTable
        logs={filteredLogs}
        loading={loading}
        showUsername={false}
        title="Your Access Attempts"
        description="Review your previous application access evaluations and their decisions."
      />
    </div>
  );
};

export default DeveloperAccessHistory;
