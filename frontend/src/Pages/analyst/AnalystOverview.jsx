
import { useCallback, useEffect, useMemo, useState } from "react";
import { useDispatch } from "react-redux";
import { RefreshCw } from "lucide-react";

import { Button } from "../../components/ui";

import { showNotification } from "../../Store/Slice/notificationSlice";
import { setLastUpdated } from "../../Store/Slice/analyticsSlice";

import { logService } from "../../services";

import { RecentAccessActivity } from "../../features/analytics/components";

import {
  SecurityAnalyticsStats,
  SecurityActivityChart,
  RiskDistributionChart,
  TrustScoreChart,
} from "../../features/security-analytics/components";

const AnalystOverview = () => {
  const dispatch = useDispatch();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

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
            "Failed to load security analytics.",
        }),
      );
    } finally {
      setLoading(false);
    }
  }, [dispatch]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  // Validate numerical values between 0 and 100
  const isValidScore = (value) => {
    if (value === null || value === undefined || value === "") {
      return false;
    }

    const score = Number(value);

    return Number.isFinite(score) && score >= 0 && score <= 100;
  };

  // Security statistics
  const stats = useMemo(
    () => ({
      totalRequests: logs.length,
      allowed: logs.filter((log) => log.decision === "ALLOW").length,
      review: logs.filter((log) => log.decision === "REVIEW").length,
      blocked: logs.filter((log) => log.decision === "BLOCK").length,
    }),
    [logs],
  );

  // Seven-day security activity
  const activityData = useMemo(() => {
    const days = [];

    for (let i = 6; i >= 0; i--) {
      const date = new Date();
      date.setHours(0, 0, 0, 0);
      date.setDate(date.getDate() - i);

      const key = [
        date.getFullYear(),
        String(date.getMonth() + 1).padStart(2, "0"),
        String(date.getDate()).padStart(2, "0"),
      ].join("-");

      days.push({
        key,
        date: date.toLocaleDateString("en-IN", {
          day: "2-digit",
          month: "short",
        }),
        allowed: 0,
        review: 0,
        blocked: 0,
      });
    }

    const dayMap = new Map(days.map((day) => [day.key, day]));

    logs.forEach((log) => {
      if (!log.created_at) return;

      const date = new Date(log.created_at);

      if (Number.isNaN(date.getTime())) return;

      const key = [
        date.getFullYear(),
        String(date.getMonth() + 1).padStart(2, "0"),
        String(date.getDate()).padStart(2, "0"),
      ].join("-");

      const day = dayMap.get(key);

      if (!day) return;

      if (log.decision === "ALLOW") day.allowed++;
      if (log.decision === "REVIEW") day.review++;
      if (log.decision === "BLOCK") day.blocked++;
    });

    return days.map(({ key, ...day }) => day);
  }, [logs]);

  // ML risk distribution
  const riskData = useMemo(() => {
    const validLogs = logs.filter((log) => isValidScore(log.ml_risk));

    return [
      {
        name: "HIGH",
        value: validLogs.filter((log) => Number(log.ml_risk) >= 70).length,
      },
      {
        name: "MEDIUM",
        value: validLogs.filter(
          (log) =>
            Number(log.ml_risk) >= 40 && Number(log.ml_risk) < 70,
        ).length,
      },
      {
        name: "LOW",
        value: validLogs.filter((log) => Number(log.ml_risk) < 40).length,
      },
    ];
  }, [logs]);

  // Trust score distribution
  const trustData = useMemo(() => {
    const validLogs = logs.filter((log) =>
      isValidScore(log.trust_score),
    );

    return [
      {
        name: "HIGH",
        value: validLogs.filter(
          (log) => Number(log.trust_score) >= 80,
        ).length,
      },
      {
        name: "MEDIUM",
        value: validLogs.filter(
          (log) =>
            Number(log.trust_score) >= 50 &&
            Number(log.trust_score) < 80,
        ).length,
      },
      {
        name: "LOW",
        value: validLogs.filter(
          (log) => Number(log.trust_score) < 50,
        ).length,
      },
    ];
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

      {/* Security Statistics */}
      <SecurityAnalyticsStats
        stats={stats}
        loading={loading}
      />

        <SecurityActivityChart
          data={activityData}
          loading={loading}
        />
      {/* Security Activity and ML Risk */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">

        <RiskDistributionChart
          data={riskData}
          loading={loading}
        />

        {/* Trust Score Distribution */}
        <TrustScoreChart
          data={trustData}
          loading={loading}
        />
      </div>


      {/* Recent Access Activity */}
      <RecentAccessActivity
        logs={logs}
        loading={loading}
      />
    </div>
  );
};

export default AnalystOverview;
