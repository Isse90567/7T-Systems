import { Trash2 } from "lucide-react";
import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatDate } from "@/lib/format";
import type { AdminUser } from "../types";

export function AdminUsersTable({
  users,
  onSelect,
  onRoleChange,
  onStatusChange,
  onDelete,
}: {
  users: AdminUser[];
  onSelect: (user: AdminUser) => void;
  onRoleChange: (id: string, role: string) => void;
  onStatusChange: (id: string, status: string) => void;
  onDelete: (user: AdminUser) => void;
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>User</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Role</TableHead>
          <TableHead>Account status</TableHead>
          <TableHead>Joined</TableHead>
          <TableHead>Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {users.map((user) => (
          <TableRow key={user.user_id}>
            <TableCell>
              <button type="button" className="text-left" onClick={() => onSelect(user)}>
                <span className="block font-medium">{user.full_name ?? "Unnamed user"}</span>
                <span className="block text-xs text-muted-foreground">{user.email ?? user.user_id}</span>
              </button>
            </TableCell>
            <TableCell>
              <StatusBadge value={user.account_status ?? "UNKNOWN"} />
            </TableCell>
            <TableCell>
              <Select
                aria-label="Role"
                className="h-8 w-28"
                value={user.role ?? "TRADER"}
                onClick={(event) => event.stopPropagation()}
                onChange={(event) => onRoleChange(user.user_id, event.target.value)}
              >
                <option value="TRADER">TRADER</option>
                <option value="ADMIN">ADMIN</option>
              </Select>
            </TableCell>
            <TableCell>
              <Select
                aria-label="Account status"
                className="h-8 w-32"
                value={user.account_status ?? "ACTIVE"}
                onClick={(event) => event.stopPropagation()}
                onChange={(event) => onStatusChange(user.user_id, event.target.value)}
              >
                <option value="ACTIVE">ACTIVE</option>
                <option value="SUSPENDED">SUSPENDED</option>
              </Select>
            </TableCell>
            <TableCell className="whitespace-nowrap text-muted-foreground">{formatDate(user.created_at)}</TableCell>
            <TableCell>
              <Button variant="ghost" size="icon" aria-label="Delete user" onClick={() => onDelete(user)}>
                <Trash2 className="h-4 w-4 text-destructive" />
              </Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
