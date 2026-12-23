
import { useCallback, useEffect, useMemo, useState } from "react";
import { useDispatch } from "react-redux";
import { RefreshCw } from "lucide-react";

import { Button } from "../../components/ui";

import { showNotification } from "../../Store/Slice/notificationSlice";
import { logService } from "../../services";

import { RecentAccessActivity } from "../../features/analytics/components";

import {
  SecurityAnalyticsStats,
  SecurityActivityChart,
  RiskDistributionChart,
  TrustScoreChart,
} from "../../features/security-analytics/components";

const SecurityAnalytics = () => {
  const dispatch = useDispatch();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  // Fetch access logs
  const fetchLogs = useCallback(async () => {
    try {
      setLoading(true);

      const response = await logService.getLogs();

      setLogs(response.logs || []);
    } catch (error) {
      dispatch(
        showNotification({
          message:
            error.response?.data?.detail ||
            "Failed to load security analytics.",
          type: "error",
          category: "system",
        }),
      );
    } finally {
      setLoading(false);
    }
  }, [dispatch]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  // Calculate security statistics
  const stats = useMemo(
    () => ({
      totalRequests: logs.length,
      allowed: logs.filter((log) => log.decision === "ALLOW").length,
      review: logs.filter((log) => log.decision === "REVIEW").length,
      blocked: logs.filter((log) => log.decision === "BLOCK").length,
    }),
    [logs],
  );

  // Prepare ML risk distribution
  const riskData = useMemo(() => {
    const attack = logs.filter((log) => Number(log.ml_risk) >= 50).length;
    const benign = logs.filter((log) => Number(log.ml_risk) < 50).length;

    return [
      { name: "ATTACK", value: attack },
      { name: "BENIGN", value: benign },
    ];
  }, [logs]);

  // Prepare trust score distribution
  const trustData = useMemo(
    () => [
      {
        name: "HIGH",
        value: logs.filter((log) => Number(log.trust_score) >= 80).length,
      },
      {
        name: "MEDIUM",
        value: logs.filter(
          (log) =>
            Number(log.trust_score) >= 50 &&
            Number(log.trust_score) < 80,
        ).length,
      },
      {
        name: "LOW",
        value: logs.filter((log) => Number(log.trust_score) < 50).length,
      },
    ],
    [logs],
  );

  return (
    <div className="space-y-6">
      {/* Refresh */}
      <div className="flex justify-end">
        <Button
          size="md"
          onClick={fetchLogs}
          loading={loading}
          disabled={loading}
          className="px-4!"
        >
          <RefreshCw size={16} />
          Refresh
        </Button>
      </div>

      {/* Statistics */}
      <SecurityAnalyticsStats stats={stats} loading={loading} />

      {/* Security Activity */}
      <SecurityActivityChart logs={logs} loading={loading} />

      {/* Risk and Trust Distribution */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <RiskDistributionChart data={riskData} loading={loading} />

        <TrustScoreChart data={trustData} loading={loading} />
      </div>

      {/* Recent Access Activity */}
      <RecentAccessActivity logs={logs} loading={loading} />
    </div>
  );
};

export default SecurityAnalytics;
