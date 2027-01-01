import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { AppWindow } from "lucide-react";

import { authService } from "../../services";
import { EmptyState } from "../../components/ui";
import { RequestAccessButton } from "../../features/applications/components";
import { showNotification } from "../../Store/Slice/notificationSlice";

const DeveloperApplications = () => {
  const dispatch = useDispatch();

  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchApplications = async () => {
      try {
        setLoading(true);

        const data = await authService.getMyApplications();
        setApplications(data.applications || []);
      } catch (error) {
        dispatch(
          showNotification({
            message:
              error.response?.data?.detail ||
              "Unable to load developer applications.",
            type: "error",
            category: "system",
          }),
        );
      } finally {
        setLoading(false);
      }
    };

    fetchApplications();
  }, [dispatch]);

  if (loading) {
    return <p className="text-muted">Loading applications...</p>;
  }

  return (
    <div className="space-y-6">
      {applications.length === 0 ? (
        <EmptyState
          title="No applications available"
          description="No applications are currently assigned to your developer role."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {applications.map((app, index) => (
            <div
              key={`${app}-${index}`}
              className="card-base flex flex-col p-4"
            >
              <div className="flex items-center gap-3">
                <div className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
                  <AppWindow size={21} />
                </div>

                <div className="min-w-0">
                  <h3 className="truncate text-sm font-semibold text-primary-text">
                    {app}
                  </h3>

                  <p className="mt-1 text-xs text-allow">
                    Application Assigned
                  </p>
                </div>
              </div>

              <RequestAccessButton appName={app} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default DeveloperApplications;
