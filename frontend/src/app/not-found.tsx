import React from "react";
import Link from "next/link";
import { FileQuestion } from "lucide-react";
import { buttonStyles } from "@/components/ui/Button";

/**
 * Page shown for any address the app does not serve.
 *
 * @returns A short explanation with a link back to the meeting list.
 */
export default function NotFound() {
  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-4 px-6 py-24 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-full bg-surface text-ink-muted">
        <FileQuestion aria-hidden="true" className="h-5 w-5" />
      </span>
      <h1 className="text-lg font-medium text-ink">Không tìm thấy trang</h1>
      <p className="max-w-sm text-sm text-ink-muted">Địa chỉ này không tồn tại hoặc đã bị di chuyển.</p>
      <Link href="/" className={buttonStyles({ variant: "primary" })}>
        Về trang chủ
      </Link>
    </main>
  );
}
