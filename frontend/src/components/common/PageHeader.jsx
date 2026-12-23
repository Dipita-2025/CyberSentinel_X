import { useLocation } from "react-router-dom";
import { useSelector } from "react-redux";

const PAGE_CONFIG = {
  "/admin/dashboard": {
    title: "Overview",
    subtitle: "Monitor your security platform at a glance.",
    section: "Administration",
  },
  "/admin/users": {
    title: "User Management",
    subtitle: "Manage users, accounts and assigned roles.",
    section: "Administration",
  },
  "/admin/roles": {
    title: "Role Management",
    subtitle: "Create and manage application roles.",
    section: "Administration",
  },
  "/admin/applications": {
    title: "Application Management",
    subtitle: "Register and manage protected applications.",
    section: "Administration",
  },
  "/admin/permissions": {
    title: "Permission Management",
    subtitle: "Control application access for different roles.",
    section: "Administration",
  },
  "/admin/logs": {
    title: "Access Logs",
    subtitle: "Review and monitor application access activity.",
    section: "Security",
  },
  "/admin/analytics": {
    title: "Security Analytics",
    subtitle: "Analyze threats, trust scores and security activity.",
    section: "Security",
  },
  "/admin/approvals": {
    title: "Approval Management",
    subtitle: "Review pending access requests.",
    section: "Administration",
  },
  "/admin/settings": {
    title: "System Settings",
    subtitle: "Manage your platform configuration.",
    section: "System",
  },
  "/analyst/dashboard": {
    title: "Overview",
    subtitle: "Monitor your security operations at a glance.",
    section: "Security",
  },
  "/analyst/threats": {
    title: "Threat Monitoring",
    subtitle: "Monitor access threats, risk levels and security decisions.",
    section: "Security",
  },
  "/analyst/analytics": {
    title: "ML Analytics",
    subtitle: "Analyze machine learning risk predictions and security trends.",
    section: "Security",
  },
  "/developer/dashboard": {
    title: "Overview",
    subtitle: "Monitor your development workspace.",
    section: "Developer",
  },
  "/developer/applications": {
    title: "Applications",
    subtitle: "Explore and manage your registered applications.",
    section: "Developer",
  },
  "/developer/source-code": {
    title: "Source Code Management",
    subtitle: "Manage source code and application integrations.",
    section: "Developer",
  },
  "/developer/request-access": {
    title: "Request Access",
    subtitle: "Request permissions for protected resources.",
    section: "Developer",
  },
  "/developer/history": {
    title: "Access History",
    subtitle: "Review your previous access requests and decisions.",
    section: "Developer",
  },
  "/employee/dashboard": {
    title: "Overview",
    subtitle: "Your secure workspace at a glance.",
    section: "Employee",
  },
  "/employee/request-access": {
    title: "Request Access",
    subtitle: "Request access to protected applications.",
    section: "Employee",
  },
  "/employee/applications": {
    title: "Available Applications",
    subtitle: "Explore applications available to you.",
    section: "Employee",
  },
  "/employee/history": {
    title: "Access History",
    subtitle: "Track your access requests and their decisions.",
    section: "Employee",
  },
  "/profile": {
    title: "Profile",
  },
};

const PageHeader = () => {
  const location = useLocation();

  const lastUpdated = useSelector((state) => state.analytics.lastUpdated);

  const isAnalystPage = location.pathname.startsWith("/analyst/");

  const page = PAGE_CONFIG[location.pathname] || {
    title: "CyberSentinel",
    subtitle: "Security Management Console",
    section: "Workspace",
  };

  return (
    <div className="mb-6 sm:mb-8">
      <div className="mb-2 flex items-center gap-2 text-caption text-muted">
        <span>CyberSentinel</span>
        {page.section && <span>/</span>}
        <span>{page?.section}</span>
      </div>

      <h1 className="text-head-page text-primary-text">{page.title}</h1>

      <div className="mt-2 flex flex-wrap items-center gap-3">
        <p className="text-body text-muted">{page.subtitle}</p>

        {isAnalystPage && lastUpdated && (
          <span className="text-caption text-muted">
            Last updated: {new Date(lastUpdated).toLocaleTimeString()}
          </span>
        )}
      </div>
    </div>
  );
};

export default PageHeader;
