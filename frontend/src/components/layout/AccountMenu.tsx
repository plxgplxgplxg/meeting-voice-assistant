"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { CreditCard, LogOut, Plug, ShieldCheck, Trash2, UserRound } from "lucide-react";
import { UserAvatar } from "@/components/profile/UserAvatar";
import { MenuItem, PopoverPanel } from "@/components/ui/Popover";
import type { User } from "@/types/api";

const LINKS = [
  { href: "/settings/profile", label: "Hồ sơ", icon: UserRound },
  { href: "/settings/security", label: "Bảo mật", icon: ShieldCheck },
  { href: "/settings/billing", label: "Gói cước", icon: CreditCard },
  { href: "/settings/integrations", label: "Kết nối", icon: Plug },
  { href: "/trash", label: "Thùng rác", icon: Trash2 },
] as const;

/**
 * Avatar button that opens the account pages and sign-out.
 *
 * @param props - The signed-in user and the sign-out handler.
 * @returns The button with its popover.
 */
export function AccountMenu({ user, onLogout }: { user: User; onLogout: () => void }) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const name = user.full_name || user.email;

  useEffect(() => {
    if (!open) return;
    const closeOutside = (event: PointerEvent): void => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const closeOnEscape = (event: KeyboardEvent): void => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("pointerdown", closeOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [open]);

  return (
    <div ref={rootRef} className="relative">
      <button type="button" onClick={() => setOpen((current) => !current)} aria-expanded={open} aria-label={`Tài khoản ${name}`}
        className="flex h-9 items-center rounded-full p-1 hover:bg-black/5">
        <UserAvatar name={name} url={user.avatar_url} />
      </button>
      {open && (
        <PopoverPanel className="right-0 w-60">
          <div className="border-b border-line px-3 pb-2.5 pt-1.5">
            <p className="truncate text-sm font-medium text-ink">{name}</p>
            <p className="truncate text-xs text-ink-muted">{user.email}</p>
          </div>
          <nav aria-label="Tài khoản" className="py-1">
            {LINKS.map(({ href, label, icon: Icon }) => (
              <Link key={href} href={href} onClick={() => setOpen(false)}
                className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm text-ink-soft hover:bg-surface hover:text-ink">
                <Icon aria-hidden="true" className="h-4 w-4" />
                {label}
              </Link>
            ))}
          </nav>
          <div className="border-t border-line pt-1">
            <MenuItem onClick={onLogout} className="justify-start gap-2.5">
              <LogOut aria-hidden="true" className="h-4 w-4" />
              Đăng xuất
            </MenuItem>
          </div>
        </PopoverPanel>
      )}
    </div>
  );
}
