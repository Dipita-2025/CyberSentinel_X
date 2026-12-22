import { useEffect, useState } from "react";
import { authService } from "../../services";

const AvailableApplications = () => {
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchApplications = async () => {
      try {
        setLoading(true);
        setError("");

        const data = await authService.getMyApplications();
        setApplications(data.applications || []);
      } catch (err) {
        setError(
          err.response?.data?.detail ||
            "Unable to load available applications.",
        );
      } finally {
        setLoading(false);
      }
    };

    fetchApplications();
  }, []);

  if (loading) {
    return <p className="text-muted">Loading applications...</p>;
  }

  if (error) {
    return <p className="text-blocked">{error}</p>;
  }

  return (
    <div>
      <h1 className="text-head-page text-primary-text">
        Available Applications
      </h1>

      <p className="mt-1 text-sm text-muted">
        Applications accessible to your role.
      </p>

      <div className="mt-6">
        {applications.length === 0 ? (
          <p className="text-sm text-muted">
            No applications are currently available to your account.
          </p>
        ) : (
          applications.map((app, index) => (
            <div key={`${app}-${index}`} className="card-base p-4">
              {app}
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default AvailableApplications;
