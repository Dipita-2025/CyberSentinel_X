
import { useEffect } from "react";
import { Navigate, Outlet } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";

import RoleRedirect from "./RoleRedirect";
import authService from "../../services/authService";

import {
  setCredentials,
  setAuthStatus,
  setAuthError,
  logout,
} from "../../Store/Slice/authSlice";

const PublicRoute = () => {
  const dispatch = useDispatch();

  const { isAuthenticated, status, error } = useSelector(
    (state) => state.auth
  );

  useEffect(() => {
    if (isAuthenticated || status !== "idle") {
      return;
    }

    const token = localStorage.getItem("access_token");

    if (!token) {
      return;
    }

    const restoreSession = async () => {
      dispatch(setAuthStatus("loading"));

      try {
        const user = await authService.getCurrentUser();

        dispatch(
          setCredentials({
            user,
            permissions: [],
          })
        );
      } catch (err) {
        if (err.response?.status === 401) {
          authService.logout();
          dispatch(logout());
          return;
        }

        dispatch(
          setAuthError(
            "Unable to verify your session. Please check your connection."
          )
        );
      }
    };

    restoreSession();
  }, [dispatch, isAuthenticated, status]);

  if (isAuthenticated) {
    return <RoleRedirect />;
  }

  if (!localStorage.getItem("access_token")) {
    return <Outlet />;
  }

  if (status === "idle" || status === "loading") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <div className="text-center">
          <div className="mx-auto mb-4 size-8 animate-spin rounded-full border-4 border-border border-t-accent" />
          <p className="text-body text-muted">
            Verifying your session...
          </p>
        </div>
      </div>
    );
  }

  if (status === "failed") {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-background px-4 text-center">
        <p className="text-body text-blocked">
          {error || "Unable to verify your session."}
        </p>

        <button
          type="button"
          onClick={() => dispatch(setAuthStatus("idle"))}
          className="rounded-lg bg-(--button) px-4 py-2 text-sm font-medium text-white transition hover:bg-(--button-hover)"
        >
          Retry
        </button>
      </div>
    );
  }

  return <Navigate to="/login" replace />;
};

export default PublicRoute;
