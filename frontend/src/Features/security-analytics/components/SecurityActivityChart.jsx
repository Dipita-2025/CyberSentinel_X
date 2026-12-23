
import { useMemo } from "react";

import { LineChart } from "../../../components/charts";
import { getTodayAccessActivity } from "../../../utils";

const SecurityActivityChart = ({ logs = [], loading = false }) => {
  const chartData = useMemo(
    () => getTodayAccessActivity(logs),
    [logs]
  );

  return (
    <section className="card-base min-w-0 p-4 sm:p-5">
      <div className="mb-6">
        <h3 className="text-head-sec text-primary-text">
          Security Activity Trends
        </h3>

        <p className="mt-1 text-caption text-muted">
          Today's hourly ALLOW, REVIEW, and BLOCK decisions
        </p>
      </div>

      {loading ? (
        <div className="flex h-72 items-center justify-center text-body text-muted">
          Loading security activity...
        </div>
      ) : logs.length === 0 ? (
        <div className="flex h-72 items-center justify-center text-body text-muted">
          No security activity data available.
        </div>
      ) : (
        <LineChart data={chartData} xAxisKey="hour" />
      )}
    </section>
  );
};

export default SecurityActivityChart;
