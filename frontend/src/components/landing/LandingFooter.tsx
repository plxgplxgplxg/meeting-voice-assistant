import React from "react";
import Link from "next/link";
import { BrandLink } from "@/components/layout/BrandLink";
import { LANDING_NAV_LINKS } from "./landing-content";

/**
 * Footer with the brand, section anchors and account links.
 *
 * @returns The footer element.
 */
export function LandingFooter() {
  return (
    <footer className="border-t border-line bg-canvas px-4 py-10 sm:px-6 sm:py-12">
      <div className="mx-auto flex max-w-6xl flex-col gap-8 sm:flex-row sm:justify-between">
        <div className="max-w-xs">
          <BrandLink />
          <p className="mt-3 text-[13px] leading-relaxed text-ink-muted">
            Trợ lý họp bằng giọng nói tiếng Việt: phiên âm, tóm tắt, chỉnh sửa và chia sẻ.
          </p>
        </div>
        <div className="grid grid-cols-2 gap-x-12 gap-y-6 text-[13px] sm:text-sm">
          <nav aria-label="Sản phẩm">
            <p className="font-medium text-ink">Sản phẩm</p>
            <ul className="mt-3 space-y-2">
              {LANDING_NAV_LINKS.map((link) => (
                <li key={link.href}>
                  <Link href={link.href} className="text-ink-muted hover:text-ink">
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
          <nav aria-label="Tài khoản">
            <p className="font-medium text-ink">Tài khoản</p>
            <ul className="mt-3 space-y-2">
              <li>
                <Link href="/login" className="text-ink-muted hover:text-ink">
                  Đăng nhập
                </Link>
              </li>
              <li>
                <Link href="/register" className="text-ink-muted hover:text-ink">
                  Đăng ký
                </Link>
              </li>
            </ul>
          </nav>
        </div>
      </div>
      <p className="mx-auto mt-8 max-w-6xl border-t border-line pt-5 text-[12px] text-ink-faint">
        &copy; {new Date().getFullYear()} VoiceAssistant. Bảo lưu mọi quyền.
      </p>
    </footer>
  );
}
