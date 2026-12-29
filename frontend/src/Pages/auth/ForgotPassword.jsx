
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  ShieldCheck,
  ArrowLeft,
  CheckCircle2,
  AlertCircle,
} from "lucide-react";

import authService from "../../services/authService";
import { Logo } from "../../components/ui";

const ForgotPassword = () => {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    username: "",
    email: "",
    reason: "",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [message, setMessage] = useState("");

  const handleChange = (e) => {
    const { name, value } = e.target;

    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    setError("");

    try {
      setLoading(true);

      const response = await authService.requestPasswordReset({
        username: formData.username.trim(),
        email: formData.email.trim(),
        reason: formData.reason.trim(),
      });

      setMessage(response.message);
      setSubmitted(true);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to submit your request. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-10">
      <div className="w-full max-w-md rounded-2xl border border-border bg-card p-6 shadow-2xl sm:p-8">

        <div className="mb-8 flex flex-col items-center gap-3">
          <Logo />

          <div className="flex size-14 items-center justify-center rounded-full bg-accent-light/10 text-accent-light">
            <ShieldCheck size={30} />
          </div>

          <h1 className="text-head-page text-primary-text">
            Forgot Password?
          </h1>

          <p className="text-center text-sm text-muted">
            Submit a password reset request for administrator approval.
          </p>
        </div>

        {submitted ? (
          <div className="space-y-5 text-center">
            <CheckCircle2
              size={48}
              className="mx-auto text-green-500"
            />

            <h2 className="text-lg font-semibold text-primary-text">
              Request Submitted!
            </h2>

            <p className="text-sm text-muted">
              {message}
            </p>

            <p className="text-sm text-muted">
              Your administrator must approve the request before a password
              reset link is sent to your registered email.
            </p>

            <button
              onClick={() => navigate("/login")}
              className="w-full rounded-lg bg-accent px-4 py-3 font-semibold text-white transition hover:opacity-90"
            >
              Back to Login
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-5">

            <div>
              <label className="mb-2 block text-sm font-medium text-primary-text">
                Username
              </label>

              <input
                type="text"
                name="username"
                value={formData.username}
                onChange={handleChange}
                placeholder="Enter your username"
                required
                minLength={3}
                maxLength={50}
                className="w-full rounded-lg border border-border bg-background px-4 py-3 text-primary-text outline-none focus:border-accent"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-primary-text">
                Registered Email
              </label>

              <input
                type="email"
                name="email"
                value={formData.email}
                onChange={handleChange}
                placeholder="Enter your registered email"
                required
                maxLength={254}
                className="w-full rounded-lg border border-border bg-background px-4 py-3 text-primary-text outline-none focus:border-accent"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-primary-text">
                Reason for Password Reset
              </label>

              <textarea
                name="reason"
                value={formData.reason}
                onChange={handleChange}
                placeholder="Explain why you need to reset your password"
                required
                minLength={5}
                maxLength={500}
                rows={4}
                className="w-full resize-none rounded-lg border border-border bg-background px-4 py-3 text-primary-text outline-none focus:border-accent"
              />
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-lg bg-red-500/10 p-3 text-sm text-red-500">
                <AlertCircle size={18} className="shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-accent px-4 py-3 font-semibold text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading ? "Submitting Request..." : "Submit Reset Request"}
            </button>

            <button
              type="button"
              onClick={() => navigate("/login")}
              className="flex w-full items-center justify-center gap-2 text-sm text-muted transition hover:text-accent-light"
            >
              <ArrowLeft size={16} />
              Back to Login
            </button>
          </form>
        )}
      </div>
    </main>
  );
};

export default ForgotPassword;
