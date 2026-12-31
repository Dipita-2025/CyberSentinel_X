
import { useCallback, useEffect, useMemo, useState } from "react";
import { useDispatch } from "react-redux";

import { Button } from "../../components/ui";
import { showNotification } from "../../Store/Slice/notificationSlice";
import { setLastUpdated } from "../../Store/Slice/analyticsSlice";
import { logService } from "../../services";

import { RefreshCw } from "lucide-react";

import {
  AccessLogTable,
  AccessLogFilters,
} from "../../features/access-logs/components";

import {
  ThreatMonitoringStats,
  RiskDistributionChart,
  SecurityActivityChart,
} from "../../features/security-analytics/components";

const ThreatMonitoring = () => {
  const dispatch = useDispatch();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [decision, setDecision] = useState("ALL");
  const [threatLevel, setThreatLevel] = useState("ALL");

  // Fetch access logs
  const fetchLogs = useCallback(async () => {
    try {
      setLoading(true);

      const response = await logService.getLogs();

      let receivedLogs = [];

      if (Array.isArray(response)) {
        receivedLogs = response;
      } else if (response && Array.isArray(response.logs)) {
        receivedLogs = response.logs;
      } else if (response !== null && response !== undefined) {
        throw new Error("Unexpected access logs response format.");
      }

      setLogs(receivedLogs);

      dispatch(setLastUpdated(new Date().toISOString()));
    } catch (error) {
      dispatch(
        showNotification({
          type: "error",
          message:
            error.response?.data?.detail ||
            error.message ||
            "Failed to load threat events.",
        }),
      );
    } finally {
      setLoading(false);
    }
  }, [dispatch]);

  // Initial fetch and automatic refresh
  useEffect(() => {
    fetchLogs();

    const intervalId = setInterval(() => {
      fetchLogs();
    }, 5 * 60 * 1000);

    return () => clearInterval(intervalId);
  }, [fetchLogs]);

  // ML risk distribution
  const riskData = useMemo(() => {
    const validLogs = logs.filter((log) => {
      if (
        log.ml_risk === null ||
        log.ml_risk === undefined ||
        log.ml_risk === ""
      ) {
        return false;
      }

      const risk = Number(log.ml_risk);

      return Number.isFinite(risk) && risk >= 0 && risk <= 100;
    });

    return [
      {
        name: "HIGH",
        value: validLogs.filter(
          (log) => Number(log.ml_risk) >= 70,
        ).length,
      },
      {
        name: "MEDIUM",
        value: validLogs.filter(
          (log) =>
            Number(log.ml_risk) >= 40 &&
            Number(log.ml_risk) < 70,
        ).length,
      },
      {
        name: "LOW",
        value: validLogs.filter(
          (log) => Number(log.ml_risk) < 40,
        ).length,
      },
    ];
  }, [logs]);

  // Search, decision and threat-level filtering
  const filteredLogs = useMemo(() => {
    return logs.filter((log) => {
      const username = String(log.username ?? "").toLowerCase();
      const device = String(log.device ?? "").toLowerCase();
      const searchValue = search.trim().toLowerCase();

      const matchesSearch =
        username.includes(searchValue) ||
        device.includes(searchValue);

      const matchesDecision =
        decision === "ALL" || log.decision === decision;

      const hasValidRisk =
        log.ml_risk !== null &&
        log.ml_risk !== undefined &&
        log.ml_risk !== "" &&
        Number.isFinite(Number(log.ml_risk)) &&
        Number(log.ml_risk) >= 0 &&
        Number(log.ml_risk) <= 100;

      const risk = hasValidRisk ? Number(log.ml_risk) : null;

      const matchesThreatLevel =
        threatLevel === "ALL" ||
        (risk !== null &&
          (
            (threatLevel === "HIGH" && risk >= 70) ||
            (threatLevel === "MEDIUM" && risk >= 40 && risk < 70) ||
            (threatLevel === "LOW" && risk < 40)
          ));

      return (
        matchesSearch &&
        matchesDecision &&
        matchesThreatLevel
      );
    });
  }, [logs, search, decision, threatLevel]);

  // Seven-day security activity
  const activityData = useMemo(() => {
    const days = Array.from({ length: 7 }, (_, index) => {
      const date = new Date();
      date.setHours(0, 0, 0, 0);
      date.setDate(date.getDate() - (6 - index));

      return {
        date,
        label: date.toLocaleDateString("en-IN", {
          weekday: "short",
        }),
        allowed: 0,
        review: 0,
        blocked: 0,
      };
    });

    logs.forEach((log) => {
      if (!log.created_at) return;

      const logDate = new Date(log.created_at);

      if (Number.isNaN(logDate.getTime())) return;

      const day = days.find(
        (item) =>
          item.date.toDateString() === logDate.toDateString(),
      );

      if (!day) return;

      if (log.decision === "ALLOW") day.allowed++;
      if (log.decision === "REVIEW") day.review++;
      if (log.decision === "BLOCK") day.blocked++;
    });

    return days.map(({ label, allowed, review, blocked }) => ({
      date: label,
      allowed,
      review,
      blocked,
    }));
  }, [logs]);

  return (
    <div className="space-y-6">
      {/* Dashboard Actions */}
      <div className="flex justify-end">
        <Button
          variant="primary"
          onClick={fetchLogs}
          disabled={loading}
        >
          <RefreshCw
            size={16}
            className={loading ? "animate-spin" : ""}
          />
          Refresh
        </Button>
      </div>

      {/* Threat Statistics */}
      <ThreatMonitoringStats logs={logs} />

      {/* Activity and Risk Charts */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <SecurityActivityChart
          data={activityData}
          loading={loading}
        />

        <RiskDistributionChart
          data={riskData}
          loading={loading}
        />
      </div>

      {/* Access Log Filters */}
      <AccessLogFilters
        search={search}
        onSearchChange={setSearch}
        decision={decision}
        onDecisionChange={setDecision}
        threatLevel={threatLevel}
        onThreatLevelChange={setThreatLevel}
        onClear={() => {
          setSearch("");
          setDecision("ALL");
          setThreatLevel("ALL");
        }}
      />

      {/* Threat Events */}
      <AccessLogTable
        logs={filteredLogs}
        loading={loading}
        title="Threat Events"
        description="Detailed history of access attempts with ML risk scores and security decisions"
      />
    </div>
  );
};

export default ThreatMonitoring;
