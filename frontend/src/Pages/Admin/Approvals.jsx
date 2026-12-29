
import { useEffect, useState } from "react";
import {
  CheckCircle,
  XCircle,
  RefreshCw,
  ShieldCheck,
  Clock,
  AlertCircle,
  Mail,
} from "lucide-react";

import {
  Button,
  Card,
  Badge,
} from "../../components/ui";

import passwordResetService from "../../services/passwordResetService";

const Approvals = () => {
  const [requests, setRequests] = useState([]);
  const [approvedRequests, setApprovedRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [processingId, setProcessingId] = useState(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const fetchRequests = async () => {
    try {
      setLoading(true);
      setError("");

      const [pendingResponse, approvedResponse] =
        await Promise.all([
          passwordResetService.getPendingRequests(),
          passwordResetService.getApprovedRequests(),
        ]);

      setRequests(pendingResponse.requests || []);
      setApprovedRequests(approvedResponse.requests || []);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to load password reset requests."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRequests();
  }, []);

  const handleApprove = async (requestId) => {
    if (!window.confirm("Approve this password reset request?")) {
      return;
    }

    try {
      setProcessingId(requestId);
      setError("");
      setMessage("");

      const response =
        await passwordResetService.approveRequest(requestId);

      setMessage(response.message);
      await fetchRequests();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to approve the request."
      );
    } finally {
      setProcessingId(null);
    }
  };

  const handleReject = async (requestId) => {
    if (!window.confirm("Reject this password reset request?")) {
      return;
    }

    try {
      setProcessingId(requestId);
      setError("");
      setMessage("");

      const response =
        await passwordResetService.rejectRequest(requestId);

      setMessage(response.message);
      await fetchRequests();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to reject the request."
      );
    } finally {
      setProcessingId(null);
    }
  };

  const handleResend = async (requestId) => {
    if (!window.confirm("Resend the password reset email?")) {
      return;
    }

    try {
      setProcessingId(requestId);
      setError("");
      setMessage("");

      const response =
        await passwordResetService.resendRequest(requestId);

      setMessage(response.message);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to resend the reset email."
      );
    } finally {
      setProcessingId(null);
    }
  };

  return (
    <div className="space-y-6">

      {/* Page Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-head-page">
            Password Reset Approvals
          </h1>

          <p className="text-body mt-1">
            Review and manage employee password reset requests.
          </p>
        </div>

        <Button
          variant="outline"
          onClick={fetchRequests}
          disabled={loading || processingId !== null}
        >
          <RefreshCw size={16} />
          Refresh
        </Button>
      </div>

      {/* Success Message */}
      {message && (
        <div className="flex items-center gap-2 rounded-lg border border-allow/30 bg-allow/10 p-3 text-sm text-allow">
          <CheckCircle size={18} />
          {message}
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-blocked/30 bg-blocked/10 p-3 text-sm text-blocked">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      {loading ? (
        <div className="py-10 text-center text-muted">
          Loading password reset requests...
        </div>
      ) : (
        <>
          {/* Pending Requests */}
          <section className="space-y-4">

            <div>
              <h2 className="text-head-sec">
                Pending Requests ({requests.length})
              </h2>

              <p className="text-body mt-1">
                Requests waiting for administrator review.
              </p>
            </div>

            {requests.length === 0 ? (
              <Card className="text-center">
                <ShieldCheck
                  size={32}
                  className="mx-auto mb-3 text-muted"
                />

                <p className="font-semibold text-primary-text">
                  No Pending Requests
                </p>

                <p className="text-caption mt-1">
                  All password reset requests have been reviewed.
                </p>
              </Card>
            ) : (
              <div className="space-y-4">
                {requests.map((request) => (
                  <Card key={request.id}>
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <h3 className="font-semibold text-primary-text">
                          {request.username}
                        </h3>

                        <p className="text-body mt-1">
                          {request.submitted_email}
                        </p>
                      </div>

                      <Badge variant="pending">
                        <Clock size={13} className="mr-1 inline" />
                        PENDING
                      </Badge>
                    </div>

                    <div className="mt-4 space-y-2 text-sm text-primary-text">
                      <p>
                        <strong>Request ID:</strong> {request.id}
                      </p>

                      <p>
                        <strong>Reason:</strong> {request.reason}
                      </p>

                      <p className="text-muted">
                        <strong>Requested:</strong>{" "}
                        {request.requested_at}
                      </p>
                    </div>

                    <div className="mt-5 flex flex-wrap gap-3">
                      <Button
                        variant="primary"
                        onClick={() => handleApprove(request.id)}
                        disabled={processingId !== null}
                        loading={processingId === request.id}
                      >
                        <CheckCircle size={16} />
                        Approve
                      </Button>

                      <Button
                        variant="danger"
                        onClick={() => handleReject(request.id)}
                        disabled={processingId !== null}
                      >
                        <XCircle size={16} />
                        Reject
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </section>

          {/* Approved Requests */}
          <section className="space-y-4">

            <div>
              <h2 className="text-head-sec">
                Approved Requests ({approvedRequests.length})
              </h2>

              <p className="text-body mt-1">
                Resend password reset emails when necessary.
              </p>
            </div>

            {approvedRequests.length === 0 ? (
              <Card className="text-center">
                <Mail
                  size={32}
                  className="mx-auto mb-3 text-muted"
                />

                <p className="font-semibold text-primary-text">
                  No Approved Requests
                </p>

                <p className="text-caption mt-1">
                  Approved requests will appear here.
                </p>
              </Card>
            ) : (
              <div className="space-y-4">
                {approvedRequests.map((request) => (
                  <Card key={request.id}>
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <h3 className="font-semibold text-primary-text">
                          {request.username}
                        </h3>

                        <p className="text-body mt-1">
                          {request.submitted_email}
                        </p>
                      </div>

                      <Badge variant="allow">
                        <CheckCircle
                          size={13}
                          className="mr-1 inline"
                        />
                        APPROVED
                      </Badge>
                    </div>

                    <div className="mt-4 space-y-2 text-sm text-primary-text">
                      <p>
                        <strong>Request ID:</strong> {request.id}
                      </p>

                      <p>
                        <strong>Reason:</strong> {request.reason}
                      </p>
                    </div>

                    <div className="mt-5">
                      <Button
                        variant="primary"
                        onClick={() => handleResend(request.id)}
                        disabled={processingId !== null}
                        loading={processingId === request.id}
                      >
                        <Mail size={16} />
                        Resend Reset Email
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
};

export default Approvals;
