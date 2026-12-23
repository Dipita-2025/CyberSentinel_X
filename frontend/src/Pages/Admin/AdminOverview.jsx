
import { useEffect, useState } from "react";

import { analyticsService } from "../../services";

import { useDispatch } from "react-redux";
import { showNotification } from "../../Store/Slice/notificationSlice";

import {
  DashboardStats,
  AccessActivityChart,
  DecisionDistribution,
  RecentAccessActivity,
} from "../../features/analytics/components";

import { getDecisionDistribution } from "../../utils";

const AdminOverview = () => {
  const dispatch = useDispatch();

  const [stats, setStats] = useState({
    totalUsers: 0,
    totalApplications: 0,
    totalRoles: 0,
    totalRequests: 0,
  });

  const [logs, setLogs] = useState([]);
  const [decisionData, setDecisionData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        setLoading(true);
        setError("");

        const data = await analyticsService.getDashboardData();

        setStats(data.stats);
        setLogs(data.logs || []);
        setDecisionData(
          getDecisionDistribution(data.logs || []),
        );
      } catch (err) {
        const errorMessage =
          err.response?.data?.detail ||
          "Failed to load dashboard data.";

        setError(errorMessage);

        dispatch(
          showNotification({
            message: errorMessage,
            type: "error",
            category: "system",
          }),
        );
      } finally {
        setLoading(false);
      }
    };

    fetchDashboardData();
  }, [dispatch]);

  return (
    <div className="space-y-6 sm:space-y-8">
      {error && (
        <p className="text-body text-blocked">{error}</p>
      )}

      <DashboardStats
        stats={stats}
        loading={loading}
      />

      <AccessActivityChart
        logs={logs}
        loading={loading}
      />

      <section className="xl:w-[50%]">
        <DecisionDistribution
          data={decisionData}
          loading={loading}
        />
      </section>

      <RecentAccessActivity
        logs={logs}
        loading={loading}
      />
    </div>
  );
};

export default AdminOverview;
