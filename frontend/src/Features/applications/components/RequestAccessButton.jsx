import { useState } from "react";
import { useSelector, useDispatch } from "react-redux";
import { ShieldCheck, LoaderCircle } from "lucide-react";

import { Button } from "../../../components/ui";
import { accessService } from "../../../services";
import { showNotification } from "../../../Store/Slice/notificationSlice";

const AGENT_DEVICE_ID = "CYBER-DEVICE-001";

const getBrowserName = (userAgent) => {
  if (userAgent.includes("Edg/")) return "Microsoft Edge";
  if (userAgent.includes("OPR/")) return "Opera";
  if (userAgent.includes("Chrome/")) return "Chrome";
  if (userAgent.includes("Firefox/")) return "Firefox";
  if (userAgent.includes("Safari/")) return "Safari";

  return "Unknown";
};

const RequestAccessButton = ({ appName }) => {
  const dispatch = useDispatch();
  const user = useSelector((state) => state.auth.user);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleRequestAccess = async () => {
    if (loading) return;

    try {
      setLoading(true);
      setResult(null);

      const userAgent = navigator.userAgent;

      const requestData = {
        agent_device_id: user?.agent_device_id || AGENT_DEVICE_ID,
        app_name: appName,
        device_info: {
          browser: getBrowserName(userAgent),
          platform:
            navigator.userAgentData?.platform ||
            navigator.platform ||
            "Unknown",
          user_agent: userAgent,
          language: navigator.language || "en",
        },
      };

      const response = await accessService.requestAccess(requestData);

      const decision = String(response?.decision || "").toUpperCase();

      setResult({
        decision,
        message: response?.message || "",
        data: response,
      });

      dispatch(
        showNotification({
          message:
            response?.message ||
            `Access assessment completed: ${decision || "Unknown decision"}.`,
          type: decision === "ALLOW" ? "success" : "info",
          category: "access",
        }),
      );
    } catch (error) {
      const detail = error.response?.data?.detail;

      const message =
        typeof detail === "string"
          ? detail
          : "Unable to process the access request.";

      dispatch(
        showNotification({
          message,
          type: "error",
          category: "access",
        }),
      );
    } finally {
      setLoading(false);
    }
  };

  const decisionStyles = {
    ALLOW: "text-allow",
    REVIEW: "text-warning",
    BLOCK: "text-blocked",
  };

  return (
    <div className="mt-4 space-y-3">
      <Button
        size="sm"
        onClick={handleRequestAccess}
        disabled={loading}
        className="w-full"
      >
        {loading ? (
          <LoaderCircle size={16} className="animate-spin" />
        ) : (
          <ShieldCheck size={16} />
        )}

        {loading ? "Assessing Access..." : "Request Access"}
      </Button>

      {result && (
        <div className="rounded-lg border border-border bg-elevated p-3">
          <p className="text-xs text-muted">Security Assessment</p>

          <p
            className={`mt-1 text-sm font-semibold ${
              decisionStyles[result.decision] || "text-primary-text"
            }`}
          >
            {result.decision || "Decision unavailable"}
          </p>

          {result.message && (
            <p className="mt-1 text-xs text-muted">{result.message}</p>
          )}
        </div>
      )}
    </div>
  );
};

export default RequestAccessButton;
