import { useCallback, useEffect, useMemo, useState } from "react";
import { useDispatch } from "react-redux";

import { Button } from "../../components/ui";
import { showNotification } from "../../Store/Slice/notificationSlice";
import { setLastUpdated } from "../../Store/Slice/analyticsSlice";
import { logService } from "../../services";

import { RefreshCw } from "lucide-react";

import { AccessLogTable } from "../../features/access-logs/components";

import {
  SecurityAnalyticsStats,
  RiskDistributionChart,
  TrustScoreChart,
  SecurityActivityChart,
  MLAnalyticsStats,
} from "../../features/security-analytics/components";

const MLAnalytics = () => {
  const dispatch = useDispatch();

  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);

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
      setLogs([]);

      dispatch(
        showNotification({
          type: "error",
          message:
            error.response?.data?.detail ||
            error.message ||
            "Failed to load ML analytics data.",
        }),
      );
    } finally {
      setLoading(false);
    }
  }, [dispatch]);

  useEffect(() => {
    fetchLogs();

    const intervalId = setInterval(
      () => {
        fetchLogs();
      },
      5 * 60 * 1000,
    );

    return () => clearInterval(intervalId);
  }, [fetchLogs]);

  // Calculate analytics statistics
  const stats = useMemo(() => {
    const validRisks = logs
      .filter(
        (log) =>
          log.ml_risk !== null &&
          log.ml_risk !== undefined &&
          log.ml_risk !== "",
      )
      .map((log) => Number(log.ml_risk))
      .filter((risk) => Number.isFinite(risk) && risk >= 0 && risk <= 100);

    const averageRisk =
      validRisks.length > 0
        ? validRisks.reduce((sum, risk) => sum + risk, 0) / validRisks.length
        : 0;

    return {
      totalRequests: logs.length,
      allowed: logs.filter((log) => log.decision === "ALLOW").length,
      review: logs.filter((log) => log.decision === "REVIEW").length,
      blocked: logs.filter((log) => log.decision === "BLOCK").length,
      averageRisk: Number(averageRisk.toFixed(2)),
    };
  }, [logs]);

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
        value: validLogs.filter((log) => Number(log.ml_risk) >= 70).length,
      },
      {
        name: "MEDIUM",
        value: validLogs.filter(
          (log) => Number(log.ml_risk) >= 40 && Number(log.ml_risk) < 70,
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
    const validLogs = logs.filter((log) => {
      if (
        log.trust_score === null ||
        log.trust_score === undefined ||
        log.trust_score === ""
      ) {
        return false;
      }

      const score = Number(log.trust_score);

      return Number.isFinite(score) && score >= 0 && score <= 100;
    });

    return [
      {
        name: "HIGH",
        value: validLogs.filter((log) => Number(log.trust_score) >= 80).length,
      },
      {
        name: "MEDIUM",
        value: validLogs.filter(
          (log) =>
            Number(log.trust_score) >= 50 && Number(log.trust_score) < 80,
        ).length,
      },
      {
        name: "LOW",
        value: validLogs.filter((log) => Number(log.trust_score) < 50).length,
      },
    ];
  }, [logs]);

  // Seven-day security activity
  const activityData = useMemo(() => {
    const days = Array.from({ length: 7 }, (_, index) => {
      const date = new Date();
      date.setDate(date.getDate() - (6 - index));

      return {
        date,
        label: date.toLocaleDateString("en-US", {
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
        (item) => item.date.toDateString() === logDate.toDateString(),
      );

      if (!day) return;

      if (log.decision === "ALLOW") day.allowed += 1;
      if (log.decision === "REVIEW") day.review += 1;
      if (log.decision === "BLOCK") day.blocked += 1;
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
      {/* Page Header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-head-page text-primary-text">ML Analytics</h1>

          <p className="mt-1 text-muted">
            Analyze machine learning risk predictions and trust engine
            performance.
          </p>
        </div>

        <Button variant="secondary" onClick={fetchLogs} disabled={loading}>
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          Refresh
        </Button>
      </div>

      {/* Average ML Risk */}
      <MLAnalyticsStats averageRisk={stats.averageRisk} loading={loading} />

      {/* Request Statistics */}
      <SecurityAnalyticsStats stats={stats} loading={loading} />

      {/* Risk and Trust Distribution */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <RiskDistributionChart data={riskData} loading={loading} />

        <TrustScoreChart data={trustData} loading={loading} />
      </div>

      {/* Security Activity */}
      <SecurityActivityChart data={activityData} loading={loading} />

      {/* Prediction History */}
      <AccessLogTable
        logs={logs}
        loading={loading}
        title="Prediction History"
        description="Historical access requests with ML risk scores and security decisions"
      />
    </div>
  );
};

export default MLAnalytics;
