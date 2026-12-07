"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FolderKanban } from "lucide-react";
import { Alert } from "@/components/ui/Alert";
import { Button, buttonStyles } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { joinProject } from "@/lib/api/projects";
import { getErrorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { queryKeys } from "@/lib/query-keys";

/**
 * Landing page of an invitation e-mail or a shared join link.
 *
 * The token travels in the query string (``?invitation=`` or ``?link=``). The user confirms
 * before joining so that merely opening a link never changes membership.
 *
 * @returns The page wrapped in a Suspense boundary required by ``useSearchParams``.
 */
export default function JoinProjectPage() {
  return (
    <Suspense fallback={null}>
      <JoinProject />
    </Suspense>
  );
}

function JoinProject() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const search = useSearchParams();
  const invitation = search.get("invitation");
  const link = search.get("link");
  const kind = invitation ? "invitation" : "link";
  const token = invitation ?? link;
  const [error, setError] = useState<string | null>(null);

  const join = useMutation({
    mutationFn: () => joinProject(kind, token ?? ""),
    onSuccess: async (joined) => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.projects(user?.id ?? null) });
      router.replace(`/projects/${joined.project_id}`);
    },
    onError: (cause: unknown) => setError(getErrorMessage(cause, "Không thể tham gia dự án.")),
  });

  return (
    <div className="mx-auto max-w-md pt-6 sm:pt-12">
      <Card className="space-y-5 p-6 text-center">
        <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-surface text-ink-muted">
          <FolderKanban aria-hidden="true" className="h-5 w-5" />
        </span>
        {token ? (
          <>
            <div className="space-y-1.5">
              <h1 className="text-lg font-medium text-ink">Tham gia dự án</h1>
              <p className="text-sm text-ink-muted">
                {user ? `Bạn đang đăng nhập với ${user.email}.` : ""} Xác nhận để thêm dự án này vào tài khoản của bạn.
              </p>
            </div>
            {error && <Alert>{error}</Alert>}
            <div className="flex flex-col gap-2 sm:flex-row sm:justify-center">
              <Link href="/projects" className={buttonStyles({ variant: "ghost" })}>
                Để sau
              </Link>
              <Button variant="primary" loading={join.isPending} onClick={() => join.mutate()}>
                Tham gia
              </Button>
            </div>
          </>
        ) : (
          <>
            <h1 className="text-lg font-medium text-ink">Liên kết không hợp lệ</h1>
            <p className="text-sm text-ink-muted">Liên kết mời thiếu mã tham gia. Hãy xin chủ dự án một liên kết mới.</p>
            <Link href="/projects" className={buttonStyles({ variant: "secondary" })}>
              Về danh sách dự án
            </Link>
          </>
        )}
      </Card>
    </div>
  );
}
