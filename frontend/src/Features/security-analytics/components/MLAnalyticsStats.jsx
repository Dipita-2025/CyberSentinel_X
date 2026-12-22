import { Brain } from "lucide-react";

import { StatCard } from "../../../components/ui";

const MLAnalyticsStats = ({ averageRisk = 0, loading = false }) => {
  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <StatCard
        title="Average ML Risk"
        value={loading ? "—" : `${Number(averageRisk).toFixed(2)}%`}
        description="Average predicted risk across access requests"
        icon={Brain}
      />
    </section>
  );
};

export default MLAnalyticsStats;
