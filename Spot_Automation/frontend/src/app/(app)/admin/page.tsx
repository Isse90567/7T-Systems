"use client";

import { useState } from "react";
import { Search, ShieldAlert } from "lucide-react";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { DetailList } from "@/components/detail-list";
import { DetailDrawer } from "@/components/detail-drawer";
import { PageHeader } from "@/components/page-header";
import { Pagination } from "@/components/pagination";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { useAuthorization } from "@/features/authentication/hooks";
import { useDeleteUser, useUpdateUserStatus, useUser } from "@/features/users/hooks";
import { useAuthStore } from "@/stores/auth-store";
import { AdminUsersTable } from "@/features/admin/components/admin-users-table";
import { MonitoringPanel } from "@/features/admin/components/monitoring-panel";
import { useAdminUsers, useUpdateUserRole, useUserAccess } from "@/features/admin/hooks";
import type { AdminUser } from "@/features/admin/types";

function AccessDenied() {
  return (
    <Card className="mx-auto mt-16 max-w-md p-10 text-center">
      <ShieldAlert className="mx-auto h-10 w-10 text-destructive" />
      <h1 className="mt-4 text-xl font-semibold">Access denied</h1>
      <p className="mt-2 text-sm text-muted-foreground">This area is available to administrators only.</p>
    </Card>
  );
}

export default function AdminPage() {
  const session = useAuthStore((state) => state.session);
  const role = useAuthStore((state) => state.role);
  const authQuery = useAuthorization(session?.user.id);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<AdminUser | null>(null);
  const [toDelete, setToDelete] = useState<AdminUser | null>(null);
  const [message, setMessage] = useState("");

  const usersQuery = useAdminUsers(search, status, page, Boolean(session && role === "ADMIN"));
  const accessQuery = useUserAccess(selected?.user_id ?? null);
  const detailQuery = useUser(selected?.user_id ?? null);
  const updateRole = useUpdateUserRole();
  const updateStatus = useUpdateUserStatus();
  const deleteUser = useDeleteUser();
  const users = usersQuery.data?.data ?? [];

  if (!session || authQuery.isError) return <AccessDenied />;
  if (!role) return <LoadingState label="Checking access…" rows={3} />;
  if (role !== "ADMIN") return <AccessDenied />;

  return (
    <>
      <PageHeader title="Admin" description="Manage users, roles and platform health." />
      <div className="mb-6">
        <MonitoringPanel />
      </div>

      <Card>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle>Users</CardTitle>
            <p className="mt-1 text-sm text-muted-foreground">Search accounts and update roles or statuses.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <div className="relative">
              <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
              <Input
                className="w-48 pl-8"
                placeholder="Search users"
                value={search}
                onChange={(event) => {
                  setSearch(event.target.value);
                  setPage(1);
                }}
              />
            </div>
            <Select
              className="w-36"
              aria-label="Filter by status"
              value={status}
              onChange={(event) => {
                setStatus(event.target.value);
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              <option value="ACTIVE">ACTIVE</option>
              <option value="SUSPENDED">SUSPENDED</option>
              <option value="DELETED">DELETED</option>
            </Select>
          </div>
        </CardHeader>
        <CardContent>
          {message ? <p className="mb-3 text-sm text-muted-foreground">{message}</p> : null}
          {usersQuery.isPending ? (
            <LoadingState label="Loading users…" rows={6} />
          ) : usersQuery.isError ? (
            <ErrorState error={usersQuery.error} onRetry={() => void usersQuery.refetch()} />
          ) : users.length === 0 ? (
            <EmptyState title="No users found" description="Try a different search or status filter." />
          ) : (
            <AdminUsersTable
              users={users}
              onSelect={setSelected}
              onRoleChange={(id, nextRole) => {
                setMessage("");
                updateRole.mutate(
                  { id, role: nextRole },
                  {
                    onSuccess: () => setMessage(`Role updated to ${nextRole}.`),
                    onError: (error) => setMessage(error instanceof Error ? error.message : "Could not update role."),
                  },
                );
              }}
              onStatusChange={(id, nextStatus) => {
                setMessage("");
                updateStatus.mutate(
                  { id, status: nextStatus },
                  {
                    onSuccess: () => setMessage(`Status updated to ${nextStatus}.`),
                    onError: (error) => setMessage(error instanceof Error ? error.message : "Could not update status."),
                  },
                );
              }}
              onDelete={setToDelete}
            />
          )}
          <Pagination pagination={usersQuery.data?.pagination ?? null} onPageChange={setPage} />
          {updateRole.isError || updateStatus.isError ? (
            <p className="mt-3 text-sm text-destructive">The requested change could not be applied.</p>
          ) : null}
        </CardContent>
      </Card>

      <DetailDrawer open={Boolean(selected)} title={selected?.full_name ?? "User details"} onClose={() => setSelected(null)}>
        {accessQuery.isError || detailQuery.isError ? (
          <ErrorState error={accessQuery.error ?? detailQuery.error} />
        ) : (
          <DetailList
            items={[
              { label: "Email", value: detailQuery.data?.email ?? selected?.email },
              { label: "User ID", value: selected?.user_id },
              { label: "Role", value: accessQuery.data?.role ? <Badge>{accessQuery.data.role}</Badge> : "—" },
              { label: "Account status", value: accessQuery.data?.account_status ?? selected?.account_status },
              { label: "Permissions", value: (accessQuery.data?.permissions ?? []).join(", ") || "—" },
              { label: "Full name", value: detailQuery.data?.full_name ?? selected?.full_name },
            ]}
          />
        )}
      </DetailDrawer>

      <ConfirmDialog
        open={Boolean(toDelete)}
        title="Delete this user?"
        description="The account will be marked as deleted. This action cannot be undone."
        confirmLabel="Delete user"
        loading={deleteUser.isPending}
        onCancel={() => setToDelete(null)}
        onConfirm={() => {
          if (!toDelete) return;
          deleteUser.mutate(toDelete.user_id, {
            onSuccess: () => {
              setMessage("User deleted.");
              setToDelete(null);
            },
          });
        }}
      />
    </>
  );
}
