
import { createBrowserRouter } from "react-router-dom";

import { Landing, Profile } from "../pages/common";

import {
  ProtectedRoute,
  PublicRoute,
  RoleRoute,
  RoleRedirect,
} from "../components/common";

import MainLayout from "../layouts/MainLayout";

import Login from "../pages/auth/Login";

import {
  AdminOverview,
  Users,
  Applications,
  Roles,
  Permissions,
  AccessLogs,
  SecurityAnalytics,
  Approvals,
  Settings,
} from "../pages/admin";

import {
  AnalystOverview,
  ThreatMonitoring,
  MLAnalytics,
  AnalystLogs,
  AnalystReviews,
  AnalystReports
} from "../pages/analyst";

import {
  DeveloperOverview,
  DeveloperApplications,
  SourceCodeManagement,
  DeveloperRequestAccess,
  DeveloperAccessHistory,
} from "../pages/developer";

import {
  EmployeeOverview,
  RequestAccess,
  AvailableApplications,
  MyAccessHistory,
} from "../pages/employee";

import ActivateAccount from "../Pages/auth/ActivateAccount";
import ResetPassword from "../Pages/auth/ResetPassword";
import ForgotPassword from "../Pages/auth/ForgotPassword";

const router = createBrowserRouter([
  {
    path: "/",
    element: <Landing />,
  },
  {
    element: <PublicRoute />,
    children: [
      {
        path: "/login",
        element: <Login />,
      },
      {
        path: "/activate-account",
        element: <ActivateAccount />,
      },
      {
        path: "/forgot-password",
        element: <ForgotPassword />,
      },
      {
        path: "/reset-password",
        element: <ResetPassword />,
      },
    ],
  },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <MainLayout />,
        children: [
          {
            path: "/profile",
            element: <Profile />,
          },

          // ADMIN ROUTES
          {
            element: <RoleRoute allowedRoles={["admin"]} />,
            children: [
              {
                path: "/admin/dashboard",
                element: <AdminOverview />,
              },
              {
                path: "/admin/users",
                element: <Users />,
              },
              {
                path: "/admin/applications",
                element: <Applications />,
              },
              {
                path: "/admin/roles",
                element: <Roles />,
              },
              {
                path: "/admin/permissions",
                element: <Permissions />,
              },
              {
                path: "/admin/logs",
                element: <AccessLogs />,
              },
              {
                path: "/admin/analytics",
                element: <SecurityAnalytics />,
              },
              {
                path: "/admin/approvals",
                element: <Approvals />,
              },
              {
                path: "/admin/settings",
                element: <Settings />,
              },
            ],
          },

          // SECURITY ANALYST ROUTES
          {
            element: <RoleRoute allowedRoles={["security_analyst"]} />,
            children: [
              {
                path: "/analyst/dashboard",
                element: <AnalystOverview />,
              },
              {
                path: "/analyst/threats",
                element: <ThreatMonitoring />,
              },
              {
                path: "/analyst/logs",
                element: <AnalystLogs />,
              },
              {
                path: "/analyst/analytics",
                element: <MLAnalytics />,
              },
              {
                path: "/analyst/reviews",
                element: <AnalystReviews />,
              },
              {
                path: "/analyst/reports",
                element: <AnalystReports />,
              },
            ],
          },

          // DEVELOPER ROUTES
          {
            element: <RoleRoute allowedRoles={["developer"]} />,
            children: [
              {
                path: "/developer/dashboard",
                element: <DeveloperOverview />,
              },
              {
                path: "/developer/applications",
                element: <DeveloperApplications />,
              },
              {
                path: "/developer/source-code",
                element: <SourceCodeManagement />,
              },
              {
                path: "/developer/request-access",
                element: <DeveloperRequestAccess />,
              },
              {
                path: "/developer/history",
                element: <DeveloperAccessHistory />,
              },
            ],
          },

          // EMPLOYEE ROUTES
          {
            element: <RoleRoute allowedRoles={["employee"]} />,
            children: [
              {
                path: "/employee/dashboard",
                element: <EmployeeOverview />,
              },
              {
                path: "/employee/request-access",
                element: <RequestAccess />,
              },
              {
                path: "/employee/applications",
                element: <AvailableApplications />,
              },
              {
                path: "/employee/history",
                element: <MyAccessHistory />,
              },
            ],
          },
        ],
      },
    ],
  },
]);

export default router;
