import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useDispatch } from "react-redux";

import UserForm from "../../features/users/components/UserForm";
import userService from "../../services/userService";
import { showNotification } from "../../Store/Slice/notificationSlice";

const AGENT_DEVICE_ID = "CYBER-DEVICE-001";

const getErrorMessage = (error) =>
  error?.response?.data?.detail ||
  error?.response?.data?.message ||
  error?.message ||
  "An unexpected error occurred.";

const CreateUser = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();

  const [applications, setApplications] = useState([]);
  const [applicationsLoading, setApplicationsLoading] = useState(true);
  const [loading, setLoading] = useState(false);

  const [createdUsername, setCreatedUsername] = useState("");
  const [associationComplete, setAssociationComplete] = useState(false);

  useEffect(() => {
    const loadApplications = async () => {
      try {
        const response = await userService.getApplications();

        setApplications(
          Array.isArray(response) ? response : response?.applications || [],
        );
      } catch (error) {
        dispatch(
          showNotification({
            message: getErrorMessage(error),
            type: "error",
            category: "system",
          }),
        );
      } finally {
        setApplicationsLoading(false);
      }
    };

    loadApplications();
  }, [dispatch]);

  const handleCreateUser = async (formData) => {
    setLoading(true);

    const username = createdUsername || formData.username;

    try {
      // Stage 1: Create the user once.
      if (!createdUsername) {
        await userService.createUser({
          username: formData.username,
          full_name: formData.full_name,
          email: formData.email,
          phone: formData.phone,
          department: formData.department,
          role: formData.role,
          applications: formData.applications,
        });

        setCreatedUsername(formData.username);
      }

      // Stage 2: Associate the existing agent.
      if (!associationComplete) {
        await userService.associateDevice(username, AGENT_DEVICE_ID);

        setAssociationComplete(true);
      }

      dispatch(
        showNotification({
          message:
            "User created and existing endpoint agent associated successfully.",
          type: "success",
          category: "system",
        }),
      );

      navigate("/admin/users");
    } catch (error) {
      dispatch(
        showNotification({
          message: getErrorMessage(error),
          type: "error",
          category: "system",
        }),
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-white">Create User</h2>

        <p className="text-sm text-slate-400 mt-1">
          Create a user account, assign application access, and associate the
          existing endpoint agent.
        </p>
      </div>

      {createdUsername && !associationComplete && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-4">
          <p className="text-sm text-amber-300">
            User <strong>{createdUsername}</strong> has been created. Endpoint
            agent association is still pending. Retry to complete the
            association without creating the user again.
          </p>
        </div>
      )}

      <div className="bg-slate-900 border border-slate-700 rounded-xl p-6">
        <UserForm
          onSubmit={handleCreateUser}
          loading={loading}
          applications={applications}
          applicationsLoading={applicationsLoading}
        />
      </div>
    </div>
  );
};

export default CreateUser;
