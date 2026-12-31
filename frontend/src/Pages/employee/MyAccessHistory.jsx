import { useCallback, useEffect, useMemo, useState } from "react";
import { useDispatch } from "react-redux";
import { RefreshCw } from "lucide-react";

import { logService } from "../../services";

import {
  AccessLogStats,
  AccessLogFilters,
  AccessLogTable,
} from "../../features/access-logs/components";

import { showNotification } from "../../Store/Slice/notificationSlice";
import { Button } from "../../components/ui";

const MyAccessHistory = () => {
  const dispatch = useDispatch();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [decision, setDecision] = useState("ALL");

  const fetchAccessHistory = useCallback(async () => {
    try {
      setLoading(true);

      const data = await logService.getMyAccessHistory();

      setLogs(Array.isArray(data.logs) ? data.logs : []);
    } catch (error) {
      dispatch(
        showNotification({
          message:
            error.response?.data?.detail ||
            "Failed to load your access history.",
          type: "error",
        }),
      );
    } finally {
      setLoading(false);
    }
  }, [dispatch]);

  useEffect(() => {
    fetchAccessHistory();
  }, [fetchAccessHistory]);

  const filteredLogs = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();

    return logs.filter((log) => {
      const matchesSearch = (log.device || "")
        .toLowerCase()
        .includes(normalizedSearch);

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
      {/* Summary */}
      <div className="flex flex-wrap items-center justify-end gap-3">
        <Button
          variant="primary"
          onClick={fetchAccessHistory}
          disabled={loading}
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          Refresh
        </Button>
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
        description="A record of your application access attempts and their security decisions."
      />
    </div>
  );
};

export default MyAccessHistory;
