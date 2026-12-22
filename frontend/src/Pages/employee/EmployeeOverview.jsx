import { useEffect, useState } from "react";
import { useSelector } from "react-redux";

import { authService } from "../../services";

import { useNavigate } from "react-router-dom";
import { Send } from "lucide-react";
import { Button } from "../../components/ui";

const EmployeeOverview = () => {
  const navigate = useNavigate();
  const user = useSelector((state) => state.auth.user);

  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        setLoading(true);
        setError("");

        const data = await authService.getMyApplications();
        setDashboardData(data);
      } catch (err) {
        setError(
          err.response?.data?.detail || "Unable to load employee dashboard.",
        );
      } finally {
        setLoading(false);
      }
    };

    fetchDashboardData();
  }, []);

  if (loading) {
    return <div className="text-muted">Loading dashboard...</div>;
  }

  if (error) {
    return <div className="text-blocked">{error}</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-head-page text-primary-text">Employee Dashboard</h1>
        <p className="mt-1 text-sm text-muted">
          Welcome back, {user?.username || dashboardData?.username}.
        </p>
      </div>

      <div className="card-base p-5">
        <p className="text-sm text-muted">Accessible Applications</p>
        <h2 className="mt-2 text-3xl font-bold text-accent">
          {dashboardData?.total_applications ?? 0}
        </h2>
      </div>
      <div className="card-base p-5">
        <h2 className="text-head-sec text-primary-text">Your Applications</h2>

        <p className="mt-1 text-sm text-muted">
          Applications available to your account.
        </p>

        {dashboardData?.applications?.length > 0 ? (
          <div className="mt-4 flex flex-wrap gap-2">
            {dashboardData.applications.map((app, index) => (
              <span
                key={`${app}-${index}`}
                className="rounded-lg border border-border bg-elevated px-3 py-2 text-sm text-primary-text"
              >
                {app}
              </span>
            ))}
          </div>
        ) : (
          <p className="mt-4 text-sm text-muted">
            No applications are currently assigned to your role.
          </p>
        )}
      </div>
      <div className="card-base flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-head-sec text-primary-text">
            Need access to another application?
          </h2>
          <p className="mt-1 text-sm text-muted">
            Submit an access request for an application you need.
          </p>
        </div>

        <Button
          variant="primary"
          onClick={() => navigate("/employee/request-access")}
        >
          <Send size={17} />
          Request Access
        </Button>
      </div>
    </div>
  );
};

export default EmployeeOverview;
