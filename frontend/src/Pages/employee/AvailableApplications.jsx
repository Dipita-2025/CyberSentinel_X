import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { AppWindow, ShieldCheck } from "lucide-react";

import { authService } from "../../services";
import { EmptyState } from "../../components/ui";
import { RequestAccessButton } from "../../features/applications/components";
import { showNotification } from "../../Store/Slice/notificationSlice";

const AvailableApplications = () => {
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
              "Unable to load available applications.",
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
      <div className="flex items-center gap-3">
        <div className="flex size-11 items-center justify-center rounded-xl bg-accent-light/10 text-accent-light">
          <ShieldCheck size={22} />
        </div>

        <div>
          <h2 className="text-base font-semibold text-primary-text">
            Available Applications
          </h2>
          <p className="text-xs text-muted">
            Applications assigned to your account.
          </p>
        </div>
      </div>

      {applications.length === 0 ? (
        <EmptyState
          title="No applications available"
          description="You don't currently have any applications assigned to your account."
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

export default AvailableApplications;
