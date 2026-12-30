
import { useState } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import {
  ShieldCheck,
  Eye,
  EyeOff,
  CheckCircle2,
  AlertCircle,
} from "lucide-react";

import authService from "../../services/authService";
import { Logo } from "../../components/ui";

const ResetPassword = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const token = searchParams.get("token");

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [resetComplete, setResetComplete] = useState(false);

  const handleReset = async (e) => {
    e.preventDefault();

    setError("");
    setMessage("");

    if (!token) {
      setError("Invalid password reset link. Token is missing.");
      return;
    }

    if (password.length < 8) {
      setError("Password must contain at least 8 characters.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    try {
      setLoading(true);

      const response = await authService.resetPassword({
        token: token,
        new_password: password,
      });

      setMessage(response.message);
      setResetComplete(true);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Password reset failed. Please try again."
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
            Reset Your Password
          </h1>

          <p className="text-center text-sm text-muted">
            Create a new password for your CyberSentinelX account.
          </p>
        </div>

        {resetComplete ? (
          <div className="space-y-5 text-center">
            <CheckCircle2
              size={48}
              className="mx-auto text-green-500"
            />

            <h2 className="text-lg font-semibold text-primary-text">
              Password Reset Successful!
            </h2>

            <p className="text-sm text-muted">
              {message}
            </p>

            <button
              onClick={() => navigate("/login")}
              className="w-full rounded-lg bg-accent px-4 py-3 font-semibold text-white transition hover:opacity-90"
            >
              Go to Login
            </button>
          </div>
        ) : (
          <form onSubmit={handleReset} className="space-y-5">

            {!token && (
              <div className="rounded-lg bg-red-500/10 p-3 text-sm text-red-500">
                Invalid reset link. Please check your email.
              </div>
            )}

            <div>
              <label className="mb-2 block text-sm font-medium text-primary-text">
                New Password
              </label>

              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your new password"
                  required
                  minLength={8}
                  className="w-full rounded-lg border border-border bg-background px-4 py-3 pr-12 text-primary-text outline-none focus:border-accent"
                />

                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted"
                >
                  {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
                </button>
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-primary-text">
                Confirm Password
              </label>

              <div className="relative">
                <input
                  type={showConfirmPassword ? "text" : "password"}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Confirm your new password"
                  required
                  minLength={8}
                  className="w-full rounded-lg border border-border bg-background px-4 py-3 pr-12 text-primary-text outline-none focus:border-accent"
                />

                <button
                  type="button"
                  onClick={() =>
                    setShowConfirmPassword(!showConfirmPassword)
                  }
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted"
                >
                  {showConfirmPassword ? (
                    <EyeOff size={19} />
                  ) : (
                    <Eye size={19} />
                  )}
                </button>
              </div>
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-lg bg-red-500/10 p-3 text-sm text-red-500">
                <AlertCircle size={18} className="shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading || !token}
              className="w-full rounded-lg bg-accent px-4 py-3 font-semibold text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading ? "Resetting Password..." : "Reset Password"}
            </button>

            <p className="text-center text-xs text-muted">
              Your password will be securely processed by CyberSentinelX.
            </p>
          </form>
        )}
      </div>
    </main>
  );
};

export default ResetPassword;
