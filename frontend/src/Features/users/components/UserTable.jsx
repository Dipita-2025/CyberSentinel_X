import { Pencil } from "lucide-react";
import { DataTable } from "../../../components/tables";
import { Button } from "../../../components/ui";
import UserStatus from "./UserStatus";

const UserTable = ({ users = [], loading = false, onEdit }) => {
  const columns = [
    {
      key: "username",
      label: "Username",
      sortable: true,
      render: (value) => value || "—",
    },
    {
      key: "full_name",
      label: "Full Name",
      sortable: true,
      render: (value) => value || "—",
    },
    {
      key: "email",
      label: "Email",
      sortable: true,
      render: (value) => value || "—",
    },
    {
      key: "phone",
      label: "Phone Number",
      sortable: true,
      render: (value) => value || "—",
    },
    {
      key: "role",
      label: "Role",
      sortable: true,
      render: (value) => (
        <span className="capitalize">{value?.replaceAll("_", " ") || "—"}</span>
      ),
    },
    {
      key: "status",
      label: "Status",
      sortable: false,
      render: (_, user) => <UserStatus isActive={user.is_active !== true} />,
    },
    {
      key: "actions",
      label: "Action",
      sortable: false,
      render: (_, user) => (
        <Button
          size="sm"
          onClick={() => onEdit?.(user)}
          className="px-2 sm:px-3"
          display="flex justify-center items-center gap-1"
        >
          <Pencil size={14} strokeWidth={3} />
          <span className="hidden lg:inline">Edit</span>
        </Button>
      ),
    },
  ];

  return (
    <DataTable
      columns={columns}
      data={users}
      loading={loading}
      emptyMessage="No users found."
      rowKey="id"
    />
  );
};

export default UserTable;
