import {
  UserRound,
  ShieldCheck,
  Mail,
  Phone,
  Building2,
  CalendarDays,
  Activity,
  Monitor,
} from "lucide-react";

const AccountDetails = ({ user }) => {
  const formatRole = (role) =>
    role
      ? role.replaceAll("_", " ").replace(/\b\w/g, (char) => char.toUpperCase())
      : "Not available";

  const formatDate = (date) => {
    if (!date) return "Not available";

    const parsedDate = new Date(date);

    return Number.isNaN(parsedDate.getTime())
      ? "Not available"
      : parsedDate.toLocaleString();
  };

  const details = [
    {
      label: "Username",
      value: user?.username || "Not available",
      icon: UserRound,
    },
    {
      label: "Full Name",
      value: user?.full_name || "Not available",
      icon: UserRound,
    },
    {
      label: "Email Address",
      value: user?.email || "Not available",
      icon: Mail,
    },
    {
      label: "Phone Number",
      value: user?.phone || "Not available",
      icon: Phone,
    },
    {
      label: "Department",
      value: user?.department || "Not available",
      icon: Building2,
    },
    {
      label: "Assigned Role",
      value: formatRole(user?.role),
      icon: ShieldCheck,
    },
    {
      label: "Account Status",
      value:
        user?.is_active === true
          ? "Active"
          : user?.is_active === false
            ? "Inactive"
            : "Not available",
      icon: Activity,
    },
    {
      label: "Account Created",
      value: formatDate(user?.created_at),
      icon: CalendarDays,
    },
    {
      label: "Associated Agent",
      value: user?.agent_device_id || "Not available",
      icon: Monitor,
    },
  ];

  return (
    <section className="card-base space-y-5 p-5">
      <div>
        <h3 className="text-head-sec text-primary-text">Account Details</h3>
        <p className="mt-1 text-caption text-muted">
          Your personal information, organization details and account status.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {details.map(({ label, value, icon: Icon }) => (
          <div
            key={label}
            className="flex items-center gap-3 rounded-lg border border-border bg-sidebar p-4"
          >
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-accent/10 text-accent">
              <Icon size={20} />
            </div>

            <div className="min-w-0">
              <p className="text-caption text-muted">{label}</p>
              <p
                className="wrap-break-word text-sm font-medium text-primary-text"
                title={value}
              >
                {value}
              </p>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
};

export default AccountDetails;
