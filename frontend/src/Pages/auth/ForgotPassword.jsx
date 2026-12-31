import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useDispatch } from "react-redux";
import { ShieldCheck, ArrowLeft, CheckCircle2 } from "lucide-react";

import authService from "../../services/authService";
import { Button, Input, Textarea, Logo } from "../../components/ui";
import { showNotification } from "../../Store/Slice/notificationSlice";

const ForgotPassword = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();

  const [formData, setFormData] = useState({
    username: "",
    email: "",
    reason: "",
  });

  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");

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

  const validateForm = () => {
    if (formData.username.trim().length < 3) {
      return "Username must contain at least 3 characters.";
    }

    if (formData.username.trim().length > 50) {
      return "Username cannot exceed 50 characters.";
    }

    const email = formData.email.trim();

    if (!email) {
      return "Please enter your registered email address.";
    }

    if (email.length > 254) {
      return "Email address cannot exceed 254 characters.";
    }

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!emailRegex.test(email)) {
      return "Please enter a valid email address.";
    }

    if (formData.reason.trim().length < 5) {
      return "Please provide a reason with at least 5 characters.";
    }

    if (formData.reason.trim().length > 500) {
      return "Reason cannot exceed 500 characters.";
    }

    return null;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    const validationError = validateForm();

    if (validationError) {
      notify(validationError);
      return;
    }

    try {
      setLoading(true);

      const response = await authService.requestPasswordReset({
        username: formData.username.trim(),
        email: formData.email.trim(),
        reason: formData.reason.trim(),
      });

      setSuccessMessage(
        response?.message ||
          "Your password reset request has been submitted successfully.",
      );

      setSubmitted(true);

      notify(
        "Your password reset request has been submitted successfully.",
        "success",
      );
    } catch (err) {
      const message =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to submit your request. Please try again.";

      notify(String(message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-background px-4 py-10">
      {/* Background effects */}
      <div className="pointer-events-none absolute -left-32 -top-32 h-96 w-96 rounded-full bg-accent/10 blur-3xl" />

      <div className="pointer-events-none absolute -bottom-32 -right-32 h-96 w-96 rounded-full bg-accent-light/10 blur-3xl" />

      <div className="relative z-10 w-full max-w-xl">
        <div className="card-base rounded-2xl border border-border p-6 shadow-2xl sm:p-8">
          {/* Logo */}
          <div className="mb-8 flex justify-center">
            <Logo className="justify-center!" />
          </div>
          {submitted ? (
            <div className="space-y-6 text-center">
              <div className="space-y-2">
                <h1 className="text-2xl font-bold text-primary-text">
                  Request Submitted!
                </h1>

                <p className="text-sm leading-relaxed text-muted">
                  {successMessage}
                </p>

                <p className="pt-2 text-sm leading-relaxed text-muted">
                  Your administrator must approve the request before a password
                  reset link is sent to your registered email.
                </p>
              </div>

              <Button
                type="button"
                className="w-full"
                onClick={() => navigate("/login", { replace: true })}
              >
                Back to Login
              </Button>
            </div>
          ) : (
            <>
              {/* Heading */}
              <div className="mb-8 space-y-3 text-center">
                <h1 className="text-2xl font-bold text-primary-text">
                  Forgot Password?
                </h1>

                <p className="text-sm leading-relaxed text-muted">
                  Submit a password reset request for administrator approval.
                </p>
              </div>

              <form onSubmit={handleSubmit} className="space-y-5">
                {/* Username */}
                <Input
                  label="Username"
                  id="username"
                  name="username"
                  type="text"
                  value={formData.username}
                  onChange={handleChange}
                  placeholder="Enter your username"
                  minLength={3}
                  maxLength={50}
                  autoComplete="username"
                  required
                  disabled={loading}
                />

                {/* Registered email */}
                <Input
                  label="Registered Email"
                  id="email"
                  name="email"
                  type="email"
                  value={formData.email}
                  onChange={handleChange}
                  placeholder="Enter your registered email"
                  maxLength={254}
                  autoComplete="email"
                  required
                  disabled={loading}
                />

                {/* Reason */}
                <Textarea
                  label="Reason for Password Reset"
                  name="reason"
                  value={formData.reason}
                  onChange={handleChange}
                  placeholder="Explain why you need to reset your password"
                  rows={2}
                  required
                  disabled={loading}
                  maxLength={500}
                  className="resize-none"
                />
                {/* Submit */}
                <Button
                  type="submit"
                  loading={loading}
                  disabled={loading}
                  className="w-full"
                >
                  Submit Reset Request
                </Button>

                {/* Back to login */}
                <Button
                  type="button"
                  variant="ghost"
                  disabled={loading}
                  className="w-full"
                  onClick={() => navigate("/login")}
                >
                  <ArrowLeft size={16} />
                  Back to Login
                </Button>
              </form>
            </>
          )}
        </div>
      </div>
    </main>
  );
};

export default ForgotPassword;
