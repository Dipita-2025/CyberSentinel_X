import { useMemo, useState } from "react";

import { LineChart } from "../../../components/charts";
import { getAccessActivity } from "../../../utils";

const AccessActivityChart = ({ logs = [], loading = false }) => {
  const [weekOffset, setWeekOffset] = useState(0);

  const chartData = useMemo(
    () => getAccessActivity(logs, weekOffset),
    [logs, weekOffset],
  );

  const getWeekLabel = () => {
    if (weekOffset === 0) return "Current week";
    if (weekOffset === -1) return "Previous week";

    return `${Math.abs(weekOffset)} weeks ago`;
  };

  // Find the earliest available log date.
  const earliestLog = useMemo(() => {
    const timestamps = logs
      .filter((log) => log.created_at)
      .map((log) => {
        const value = log.created_at;

        return new Date(
          /Z$|[+-]\d{2}:\d{2}$/.test(value)
            ? value
            : value.replace(" ", "T") + "Z",
        ).getTime();
      })
      .filter(Number.isFinite);

    return timestamps.length ? Math.min(...timestamps) : null;
  }, [logs]);

  const selectedWeekStart = chartData[0]?.timestamp ?? 0;

  const canGoPrevious =
    earliestLog !== null &&
    earliestLog < selectedWeekStart + 7 * 24 * 60 * 60 * 1000;

  return (
    <section className="card-base min-w-0 p-4 sm:p-5">
      <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-head-sec text-primary-text">
            Weekly Access Activity
          </h3>

          <p className="mt-1 text-caption text-muted">
            Daily application access decisions
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setWeekOffset((prev) => prev - 1)}
            disabled={!canGoPrevious}
            className="rounded-lg border border-(--border) px-3 py-2 text-sm text-primary-text transition hover:bg-(--elevated) disabled:cursor-not-allowed disabled:opacity-40"
          >
            ← Previous
          </button>

          <span className="min-w-24 text-center text-caption text-muted">
            {getWeekLabel()}
          </span>

          <button
            type="button"
            onClick={() =>
              setWeekOffset((prev) => Math.min(0, prev + 1))
            }
            disabled={weekOffset === 0}
            className="rounded-lg border border-(--border) px-3 py-2 text-sm text-primary-text transition hover:bg-(--elevated) disabled:cursor-not-allowed disabled:opacity-40"
          >
            Next →
          </button>
        </div>
      </div>

      {loading ? (
        <div className="flex h-72 items-center justify-center text-body text-muted">
          Loading access activity...
        </div>
      ) : logs.length === 0 ? (
        <div className="flex h-72 items-center justify-center text-body text-muted">
          No access activity data available.
        </div>
      ) : (
        <LineChart data={chartData} />
      )}
    </section>
  );
};

export default AccessActivityChart;