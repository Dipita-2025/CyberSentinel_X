import {
  ShieldAlert,
  AlertTriangle,
  ShieldCheck,
  Activity,
} from "lucide-react";

const ThreatMonitoringStats = ({ logs = [] }) => {
  const getRisk = (log) => Number(log.ml_risk);

  const validLogs = logs.filter(
    (log) =>
      log.ml_risk !== null &&
      log.ml_risk !== undefined &&
      Number.isFinite(getRisk(log)),
  );

  const stats = [
    {
      label: "Total Events",
      value: logs.length,
      icon: Activity,
      color: "var(--accent)",
      background: "var(--accent-light-bg)",
    },
    {
      label: "High Risk",
      value: validLogs.filter((log) => getRisk(log) >= 70).length,
      icon: ShieldAlert,
      color: "var(--blocked)",
      background: "var(--blocked-bg)",
    },
    {
      label: "Medium Risk",
      value: validLogs.filter((log) => getRisk(log) >= 40 && getRisk(log) < 70)
        .length,
      icon: AlertTriangle,
      color: "var(--review)",
      background: "var(--review-bg)",
    },
    {
      label: "Low Risk",
      value: validLogs.filter((log) => getRisk(log) < 40).length,
      icon: ShieldCheck,
      color: "var(--allow)",
      background: "var(--allow-bg)",
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {stats.map((stat) => {
        const Icon = stat.icon;

        return (
          <div
            key={stat.label}
            className="card-base flex items-center justify-between p-4 sm:p-5"
          >
            <div>
              <p className="text-caption text-muted">{stat.label}</p>
              <h3 className="mt-2 text-2xl font-bold text-primary-text">
                {stat.value.toLocaleString()}
              </h3>
            </div>

            <div
              className="flex size-11 items-center justify-center rounded-xl"
              style={{
                color: stat.color,
                backgroundColor: stat.background,
              }}
            >
              <Icon size={21} />
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default ThreatMonitoringStats;
