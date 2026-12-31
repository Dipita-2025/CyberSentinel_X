
import { useLocation } from "react-router-dom";
import { useSelector } from "react-redux";

const PAGE_CONFIG = {
  // =========================================================
  // ADMIN
  // =========================================================

  "/admin/dashboard": {
    title: "Administration Overview",
    subtitle:
      "Monitor organizational access, security activity and platform operations.",
    section: "Administration",
  },

  "/admin/users": {
    title: "User Management",
    subtitle:
      "Manage organizational accounts, user roles and account access.",
    section: "Administration",
  },

  "/admin/roles": {
    title: "Role Management",
    subtitle:
      "Define and manage organizational roles and their responsibilities.",
    section: "Administration",
  },

  "/admin/applications": {
    title: "Application Management",
    subtitle:
      "Register, configure and manage applications protected by CyberSentinel.",
    section: "Administration",
  },

  "/admin/permissions": {
    title: "Permission Management",
    subtitle:
      "Configure role-based permissions and control access to protected applications.",
    section: "Administration",
  },

  "/admin/logs": {
    title: "System Access Logs",
    subtitle:
      "Inspect organizational access attempts, security decisions and audit records.",
    section: "Security Operations",
  },

  "/admin/analytics": {
    title: "Security Analytics",
    subtitle:
      "Analyze organizational security activity, access risks and trust assessments.",
    section: "Security Operations",
  },

  "/admin/approvals": {
    title: "Approval Management",
    subtitle:
      "Review and process pending organizational access and account requests.",
    section: "Administration",
  },

  "/admin/settings": {
    title: "System Configuration",
    subtitle:
      "Configure platform security policies, authentication settings and system behavior.",
    section: "System",
  },

  // =========================================================
  // SECURITY ANALYST
  // =========================================================

  "/analyst/dashboard": {
    title: "Security Operations Overview",
    subtitle:
      "Monitor security decisions, access activity and organizational threat exposure.",
    section: "Security Operations",
  },

  "/analyst/threats": {
    title: "Threat Monitoring",
    subtitle:
      "Investigate suspicious access attempts, high-risk activity and potential threats.",
    section: "Security Operations",
  },

  "/analyst/logs": {
    title: "Access Logs",
    subtitle:
      "Examine access evaluation records, security decisions and user activity.",
    section: "Security Operations",
  },

  "/analyst/analytics": {
    title: "Machine Learning Analytics",
    subtitle:
      "Analyze ML risk predictions, attack probabilities and trust assessment trends.",
    section: "Security Intelligence",
  },

  "/analyst/reviews": {
    title: "Access Review Queue",
    subtitle:
      "Examine access attempts flagged for additional security review.",
    section: "Security Operations",
  },

  "/analyst/reports": {
    title: "Security Reports",
    subtitle:
      "Generate comprehensive reports covering access activity, risk assessments and security decisions.",
    section: "Security Intelligence",
  },

  // =========================================================
  // DEVELOPER
  // =========================================================

  "/developer/dashboard": {
    title: "Developer Workspace",
    subtitle:
      "View your assigned applications, access activity and pending access requests.",
    section: "Development",
  },

  "/developer/applications": {
    title: "My Applications",
    subtitle:
      "Explore organizational applications assigned to your account and review your access permissions.",
    section: "Development",
  },

  "/developer/request-access": {
    title: "Access Requests",
    subtitle:
      "Request additional access to organizational applications and track your request status.",
    section: "Access Management",
  },

  "/developer/history": {
    title: "My Access History",
    subtitle:
      "Review your previous access attempts, trust assessments and security decisions.",
    section: "Access Management",
  },

  // =========================================================
  // EMPLOYEE
  // =========================================================

  "/employee/dashboard": {
    title: "Employee Workspace",
    subtitle:
      "View your assigned applications, access activity and account information.",
    section: "Employee Workspace",
  },

  "/employee/request-access": {
    title: "Application Access Requests",
    subtitle:
      "Request authorization to access organizational applications and protected resources.",
    section: "Access Management",
  },

  "/employee/applications": {
    title: "My Available Applications",
    subtitle:
      "Explore organizational applications assigned to your account.",
    section: "Applications",
  },

  "/employee/history": {
    title: "My Access History",
    subtitle:
      "Track your application access attempts and review their security decisions.",
    section: "Access Management",
  },

  // =========================================================
  // COMMON
  // =========================================================

  "/profile": {
    title: "My Profile",
    subtitle:
      "View your account information and manage your personal profile.",
    section: "Account",
  },
};

const PageHeader = () => {
  const location = useLocation();

  const lastUpdated = useSelector(
    (state) => state.analytics.lastUpdated,
  );

  const isAnalystPage = location.pathname.startsWith("/analyst/");

  const page = PAGE_CONFIG[location.pathname] || {
    title: "CyberSentinel",
    subtitle: "Organizational Security Management Platform",
    section: "Workspace",
  };

  return (
    <div className="mb-6 sm:mb-8">
      {/* Breadcrumb */}
      <div className="mb-2 flex items-center gap-2 text-caption text-muted">
        <span>CyberSentinel</span>

        {page.section && (
          <>
            <span>/</span>
            <span>{page.section}</span>
          </>
        )}
      </div>

      {/* Page Title */}
      <h1 className="text-head-page text-primary-text">
        {page.title}
      </h1>

      {/* Description and Last Updated */}
      <div className="mt-2 flex flex-wrap items-center gap-3">
        <p className="text-body text-muted">
          {page.subtitle}
        </p>

        {isAnalystPage && lastUpdated && (
          <span className="text-caption text-muted">
            Last updated:{" "}
            {new Date(lastUpdated).toLocaleTimeString()}
          </span>
        )}
      </div>
    </div>
  );
};

export default PageHeader;
