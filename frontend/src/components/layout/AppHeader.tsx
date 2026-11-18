"use client";

import React from "react";
import Link from "next/link";
import { LogIn, LogOut, Radio, User } from "lucide-react";
import { QuotaBadge } from "@/components/billing/QuotaBadge";
import { useAuth } from "@/lib/auth-context";
import { BrandLink } from "./BrandLink";

/**
 * Top navigation of the signed-in app: navigation tabs, quota, account and sign-out.
 *
 * Guests who opened a share link see a login link instead of the account controls.
 *
 * @returns The sticky header.
 */
export function AppHeader() {
  const { user, logout } = useAuth();

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between gap-4">
        <div className="flex items-center gap-6">
          <BrandLink />
          {user && (
            <nav className="hidden md:flex items-center gap-1 bg-slate-100/80 p-1 rounded-xl text-xs font-bold text-slate-600">
              <Link
                href="/"
                className="px-3 py-1.5 rounded-lg hover:text-slate-900 hover:bg-white transition"
              >
                Cuộc Họp & Dự Án
              </Link>
              <Link
                href="/live"
                className="px-3 py-1.5 rounded-lg hover:text-slate-900 hover:bg-white transition flex items-center gap-1.5"
              >
                <Radio className="w-3.5 h-3.5 text-rose-500 animate-pulse" />
                <span>Thu Âm Trực Tiếp</span>
              </Link>
            </nav>
          )}
        </div>

        <div className="flex items-center gap-3">
          <QuotaBadge />
          {user ? (
            <>
              <Link
                href="/settings/profile"
                className="flex items-center gap-2 px-3 py-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-700 transition"
                title="Cài đặt tài khoản"
              >
                <User className="w-4 h-4" />
                <span className="hidden sm:inline max-w-[160px] truncate text-xs font-semibold">
                  {user.full_name || user.email}
                </span>
              </Link>
              <button
                onClick={logout}
                className="flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-xs font-semibold text-slate-700 transition"
              >
                <LogOut className="w-4 h-4" />
                <span>Đăng xuất</span>
              </button>
            </>
          ) : (
            <Link
              href="/login"
              className="flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-xs font-semibold text-white transition"
            >
              <LogIn className="w-4 h-4" />
              <span>Đăng nhập</span>
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
