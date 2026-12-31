
import { useCallback, useEffect, useMemo, useState } from "react";
import { useDispatch } from "react-redux";

import { Button } from "../../components/ui";
import { AccessLogTable } from "../../features/access-logs/components";

import { showNotification } from "../../Store/Slice/notificationSlice";
import { setLastUpdated } from "../../Store/Slice/analyticsSlice";

import { logService } from "../../services";

import { RefreshCw, Search } from "lucide-react";

const AnalystLogs = () => {
  const dispatch = useDispatch();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");

  const fetchLogs = useCallback(
    async (isRefresh = false) => {
      try {
        if (isRefresh) {
          setRefreshing(true);
        } else {
          setLoading(true);
        }

        const response = await logService.getLogs();

        const accessLogs = Array.isArray(response)
          ? response
          : response?.logs || [];

        setLogs(accessLogs);
        dispatch(setLastUpdated(new Date().toISOString()));
      } catch (error) {
        console.error("Failed to fetch analyst logs:", error);

        dispatch(
          showNotification({
            type: "error",
            message:
              error.response?.data?.detail ||
              "Failed to load access logs.",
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
    fetchLogs();
  }, [fetchLogs]);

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
        <div className="flex w-full sm:flex-row sm:items-center sm:justify-between">
      <div className="card-base relative w-full sm:max-w-md p-4 ">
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
          onClick={() => fetchLogs(true)}
          disabled={loading || refreshing}
          variant="primary"
        >
          <RefreshCw
            className={`mr-2 h-4 w-4 ${
              refreshing ? "animate-spin" : ""
            }`}
          />
          Refresh
        </Button>
      </div>

      <AccessLogTable
        logs={filteredLogs}
        loading={loading}
        showUsername={true}
        title="Access Logs"
        description="Review and investigate access activity across the CyberSentinel platform."
      />
    </div>
  );
};

export default AnalystLogs;
