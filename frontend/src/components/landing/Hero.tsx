import React from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { buttonStyles } from "@/components/ui/Button";
import { ProductMockup } from "./ProductMockup";
import { WaveBars } from "./WaveBars";

/**
 * First screen of the landing page: headline, sign-up and sign-in actions, product preview.
 *
 * Soft colour washes sit behind the preview and drift slowly unless the visitor prefers
 * reduced motion.
 *
 * @returns The hero section.
 */
export function Hero() {
  return (
    <section className="relative isolate overflow-hidden">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute -left-24 top-10 h-72 w-72 rounded-full bg-sky-200/60 blur-3xl motion-safe:animate-drift sm:h-96 sm:w-96" />
        <div
          className="absolute -right-20 top-40 h-72 w-72 rounded-full bg-violet-200/50 blur-3xl motion-safe:animate-drift sm:h-96 sm:w-96"
          style={{ animationDelay: "-4s" }}
        />
        <div className="absolute bottom-0 left-1/3 h-56 w-72 rounded-full bg-amber-100/70 blur-3xl sm:w-[28rem]" />
      </div>

      <div className="mx-auto w-full max-w-6xl px-4 pb-12 pt-10 text-center sm:px-6 sm:pb-20 sm:pt-20">
        <div className="motion-safe:animate-fade-up">
          <p className="mx-auto inline-flex items-center gap-2.5 rounded-full bg-white/80 py-1.5 pl-3 pr-3.5 text-[12px] text-ink-soft shadow-hairline backdrop-blur sm:text-[13px]">
            <WaveBars count={5} className="h-3.5 w-4 gap-[2px]" animated />
            Phiên âm tiếng Việt theo thời gian thực
          </p>
          <h1 className="mx-auto mt-5 max-w-3xl text-balance text-[28px] font-normal leading-[1.15] tracking-tight text-ink sm:mt-6 sm:text-5xl sm:font-light lg:text-[64px]">
            Biến mọi cuộc họp thành văn bản, tóm tắt và việc cần làm
          </h1>
          <p className="mx-auto mt-4 max-w-xl text-[14px] leading-relaxed text-ink-muted sm:mt-5 sm:text-lg">
            Tải file hoặc ghi âm trực tiếp. VoiceAssistant phiên âm tiếng Việt, tách từng người nói và để trợ lý AI giúp bạn chỉnh sửa, tra cứu, xuất tài liệu.
          </p>
          <div className="mt-6 flex flex-col items-stretch justify-center gap-2.5 sm:mt-8 sm:flex-row sm:items-center sm:gap-3">
            <Link href="/register" className={buttonStyles({ variant: "primary", size: "lg", className: "sm:h-12 sm:px-7 sm:text-[15px]" })}>
              Dùng thử miễn phí
              <ArrowRight aria-hidden="true" className="h-4 w-4" />
            </Link>
            <Link href="/login" className={buttonStyles({ variant: "secondary", size: "lg", className: "sm:h-12 sm:px-7 sm:text-[15px]" })}>
              Đăng nhập
            </Link>
          </div>
          <p className="mt-3 text-[12px] text-ink-faint sm:text-[13px]">Gói miễn phí, không cần thẻ thanh toán.</p>
        </div>

        <div
          className="mx-auto mt-10 max-w-5xl motion-safe:animate-fade-up sm:mt-14"
          style={{ animationDelay: "150ms" }}
        >
          <ProductMockup />
        </div>
      </div>
    </section>
  );
}
