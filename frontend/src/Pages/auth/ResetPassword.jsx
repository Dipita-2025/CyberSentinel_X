import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useDispatch } from "react-redux";
import { Eye, EyeOff, ShieldCheck, CheckCircle2 } from "lucide-react";

import { authService } from "../../services";
import { Button, Input, Logo } from "../../components/ui";
import { showNotification } from "../../Store/Slice/notificationSlice";

const ResetPassword = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const [searchParams] = useSearchParams();

  const token = searchParams.get("token");

  const [formData, setFormData] = useState({
    password: "",
    confirmPassword: "",
  });

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [loading, setLoading] = useState(false);
  const [resetComplete, setResetComplete] = useState(false);

  const notify = (message, type = "error") => {
    dispatch(
      showNotification({
        message,
        type,
        category: "essential",
      }),
    );
  };

  const handleChange = (e) => {
    const { name, value } = e.target;

    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const validatePassword = () => {
    if (!formData.password || !formData.confirmPassword) {
      return "Please fill in both password fields.";
    }

    if (formData.password.length < 8) {
      return "Password must contain at least 8 characters.";
    }

    if (formData.password.length > 128) {
      return "Password cannot exceed 128 characters.";
    }

    if (formData.password !== formData.confirmPassword) {
      return "Passwords do not match.";
    }

    return null;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!token) {
      notify(
        "Password reset token is missing. Please use the link from your password reset email.",
      );
      return;
    }

    const validationError = validatePassword();

    if (validationError) {
      notify(validationError);
      return;
    }

    try {
      setLoading(true);

      await authService.resetPassword({
        token,
        new_password: formData.password,
      });

      setResetComplete(true);

      notify(
        "Your password has been reset successfully. You can now log in with your new password.",
        "success",
      );
    } catch (err) {
      const status = err.response?.status;

      const message =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to reset your password. Please try again.";

      const normalizedMessage = String(message).toLowerCase();

      if (
        status === 409 ||
        normalizedMessage.includes("already used") ||
        normalizedMessage.includes("already consumed")
      ) {
        notify(
          "This password reset link has already been used. Please request a new password reset link.",
        );
      } else if (
        status === 400 ||
        status === 401 ||
        status === 404 ||
        normalizedMessage.includes("expired") ||
        normalizedMessage.includes("invalid token")
      ) {
        notify(
          "This password reset link is invalid or has expired. Please request a new password reset link.",
        );
      } else {
        notify(String(message));
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-background px-4 py-10">
      {/* Background effects */}
      <div className="pointer-events-none absolute -left-32 -top-32 h-96 w-96 rounded-full bg-accent/10 blur-3xl" />

      <div className="pointer-events-none absolute -bottom-32 -right-32 h-96 w-96 rounded-full bg-accent-light/10 blur-3xl" />

      <div className="relative z-10 w-full max-w-xl">
        <div className="card-base rounded-2xl border border-border p-6 shadow-2xl sm:p-8">
          {/* Logo */}
          <div className="mb-8 flex justify-center">
            <Logo className="justify-center!" />
          </div>
          {resetComplete ? (
            <div className="space-y-6 text-center">
              <div className="space-y-2">
                <h1 className="text-2xl font-bold text-primary-text">
                  Password Reset Successful
                </h1>

                <p className="text-sm leading-relaxed text-muted">
                  Your password has been successfully changed. You can now sign
                  in using your new password.
                </p>
              </div>

              <Button
                type="button"
                className="w-full"
                onClick={() => navigate("/login", { replace: true })}
              >
                Continue to Login
              </Button>
            </div>
          ) : (
            <>
              {/* Heading */}
              <div className="mb-8 space-y-3 text-center">
                <h1 className="text-2xl font-bold text-primary-text">
                  Reset Your Password
                </h1>

                <p className="text-sm leading-relaxed text-muted">
                  Create a new secure password for your CyberSentinel account.
                </p>
              </div>

              {!token ? (
                <div className="space-y-5">
                  <p className="text-center text-sm text-muted">
                    The password reset token is missing from this link. Please
                    use the complete link from your reset email.
                  </p>

                  <Button
                    type="button"
                    variant="outline"
                    className="w-full"
                    onClick={() => navigate("/forgot-password")}
                  >
                    Request New Reset Link
                  </Button>
                </div>
              ) : (
                <form onSubmit={handleSubmit} className="space-y-5">
                  {/* New password */}
                  <div className="space-y-2">
                    <label
                      htmlFor="password"
                      className="block text-sm font-medium text-primary-text"
                    >
                      New Password
                    </label>

                    <div className="relative">
                      <Input
                        id="password"
                        name="password"
                        type={showPassword ? "text" : "password"}
                        placeholder="Enter your new password"
                        value={formData.password}
                        onChange={handleChange}
                        autoComplete="new-password"
                        minLength={8}
                        maxLength={128}
                        required
                        disabled={loading}
                        className="pr-12"
                      />

                      <button
                        type="button"
                        onClick={() => setShowPassword((prev) => !prev)}
                        disabled={loading}
                        aria-label={
                          showPassword ? "Hide password" : "Show password"
                        }
                        aria-pressed={showPassword}
                        className="
                          absolute right-3 top-1/2 -translate-y-1/2
                          rounded-md p-1.5 text-muted
                          transition-colors hover:text-accent-light
                          disabled:cursor-not-allowed disabled:opacity-50
                        "
                      >
                        {showPassword ? (
                          <EyeOff size={18} />
                        ) : (
                          <Eye size={18} />
                        )}
                      </button>
                    </div>
                  </div>

                  {/* Confirm password */}
                  <div className="space-y-2">
                    <label
                      htmlFor="confirm-password"
                      className="block text-sm font-medium text-primary-text"
                    >
                      Confirm Password
                    </label>

                    <div className="relative">
                      <Input
                        id="confirm-password"
                        name="confirmPassword"
                        type={showConfirmPassword ? "text" : "password"}
                        placeholder="Confirm your new password"
                        value={formData.confirmPassword}
                        onChange={handleChange}
                        autoComplete="new-password"
                        minLength={8}
                        maxLength={128}
                        required
                        disabled={loading}
                        className="pr-12"
                      />

                      <button
                        type="button"
                        onClick={() => setShowConfirmPassword((prev) => !prev)}
                        disabled={loading}
                        aria-label={
                          showConfirmPassword
                            ? "Hide password"
                            : "Show password"
                        }
                        aria-pressed={showConfirmPassword}
                        className="
                          absolute right-3 top-1/2 -translate-y-1/2
                          rounded-md p-1.5 text-muted
                          transition-colors hover:text-accent-light
                          disabled:cursor-not-allowed disabled:opacity-50
                        "
                      >
                        {showConfirmPassword ? (
                          <EyeOff size={18} />
                        ) : (
                          <Eye size={18} />
                        )}
                      </button>
                    </div>
                  </div>

                  {/* Password requirements */}
                  <div className="rounded-lg border border-border bg-elevated/50 p-3">
                    <p className="mb-2 text-xs font-semibold text-primary-text">
                      Password requirements
                    </p>

                    <ul className="space-y-1 text-xs text-muted">
                      <li className="flex items-center gap-2">
                        <CheckCircle2
                          size={13}
                          className={
                            formData.password.length >= 8
                              ? "text-allow"
                              : "text-muted"
                          }
                        />
                        At least 8 characters
                      </li>

                      <li className="flex items-center gap-2">
                        <CheckCircle2
                          size={13}
                          className={
                            formData.password.length > 0 &&
                            formData.password.length <= 128
                              ? "text-allow"
                              : "text-muted"
                          }
                        />
                        No more than 128 characters
                      </li>

                      <li className="flex items-center gap-2">
                        <CheckCircle2
                          size={13}
                          className={
                            formData.password.length > 0 &&
                            formData.password === formData.confirmPassword
                              ? "text-allow"
                              : "text-muted"
                          }
                        />
                        Passwords must match
                      </li>
                    </ul>
                  </div>

                  <Button
                    type="submit"
                    loading={loading}
                    disabled={loading}
                    className="w-full"
                  >
                    Reset Password
                  </Button>
                </form>
              )}

              <div className="mt-6 border-t border-border pt-5 text-center">
                <p className="text-sm text-muted">
                  Remember your password?{" "}
                  <Link
                    to="/login"
                    className="font-medium text-accent transition-colors hover:text-accent-light"
                  >
                    Sign in
                  </Link>
                </p>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default ResetPassword;
