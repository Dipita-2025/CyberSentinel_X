import { useEffect, useState } from "react";
import { useDispatch } from "react-redux";
import { AppWindow, ArrowRight, LoaderCircle } from "lucide-react";

import { authService } from "../../services";
import { showNotification } from "../../Store/Slice/notificationSlice";
import { Button, Select } from "../../components/ui";

const RequestAccess = () => {
  const dispatch = useDispatch();

  const [applications, setApplications] = useState([]);
  const [selectedApplication, setSelectedApplication] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchApplications = async () => {
      try {
        const data = await authService.getMyApplications();

        setApplications(data.applications || []);
      } catch (error) {
        dispatch(
          showNotification({
            message:
              error.response?.data?.detail ||
              "Failed to load available applications.",
            type: "error",
          }),
        );
      } finally {
        setLoading(false);
      }
    };

    fetchApplications();
  }, [dispatch]);

  const handleContinue = () => {
    if (!selectedApplication) {
      dispatch(
        showNotification({
          message: "Please select an application.",
          type: "error",
        }),
      );
      return;
    }

    // Next step: integrate the access evaluation form.
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-head-page text-primary-text">Request Access</h1>

        <p className="mt-1 text-sm text-muted">
          Select an application to begin the access evaluation process.
        </p>
      </div>

      {/* Application Selection */}
      <section className="card-base max-w-2xl space-y-5 p-5 sm:p-6">
        <div className="flex items-center gap-3">
          <div className="flex size-11 items-center justify-center rounded-xl bg-accent/10 text-accent">
            <AppWindow size={22} />
          </div>

          <div>
            <h2 className="text-head-sec text-primary-text">
              Select Application
            </h2>

            <p className="text-caption text-muted">
              Choose from your assigned applications.
            </p>
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-2 py-8 text-muted">
            <LoaderCircle size={20} className="animate-spin" />
            <span className="text-sm">Loading applications...</span>
          </div>
        ) : applications.length === 0 ? (
          <div className="rounded-xl border border-border bg-elevated/50 p-5 text-center">
            <p className="text-sm text-muted">
              No applications are currently assigned to your role.
            </p>
          </div>
        ) : (
          <>
            <div className="space-y-2">
              <label className="text-sm font-medium text-primary-text">
                Application
              </label>

              <Select
                name="application"
                value={selectedApplication}
                onChange={setSelectedApplication}
                placeholder="Select an application"
                options={applications.map((application) => ({
                  value: application,
                  label: application,
                }))}
              />
            </div>

            <div className="flex justify-end">
              <Button
                variant="primary"
                onClick={handleContinue}
                disabled={!selectedApplication}
              >
                Continue
                <ArrowRight size={17} />
              </Button>
            </div>
          </>
        )}
      </section>
    </div>
  );
};

export default RequestAccess;
