import React from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { buttonStyles } from "@/components/ui/Button";
import { WaveBars } from "./WaveBars";

/**
 * Closing call to action on a dark panel with an animated waveform.
 *
 * @returns The banner section.
 */
export function CtaBanner() {
  return (
    <section className="px-4 pb-14 sm:px-6 sm:pb-24">
      <div className="relative mx-auto max-w-6xl overflow-hidden rounded-2xl bg-ink px-5 pb-28 pt-12 text-center sm:rounded-3xl sm:px-10 sm:pb-36 sm:pt-20">
        <WaveBars
          count={72}
          className="absolute inset-x-0 bottom-0 h-24 opacity-20 sm:h-32"
          activeClassName="bg-white"
          idleClassName="bg-white"
          animated
        />
        <div className="relative">
          <h2 className="mx-auto max-w-2xl text-balance text-[24px] font-normal leading-[1.2] tracking-tight text-white sm:text-4xl sm:font-light lg:text-[44px]">
            Cuộc họp tiếp theo, đừng ghi chú bằng tay
          </h2>
          <div className="mt-6 flex flex-col items-stretch justify-center gap-2.5 sm:mt-8 sm:flex-row sm:items-center sm:gap-3">
            <Link
              href="/register"
              className={buttonStyles({ size: "lg", className: "sm:h-12 sm:px-7 sm:text-[15px]" })}
            >
              Dùng thử miễn phí
              <ArrowRight aria-hidden="true" className="h-4 w-4" />
            </Link>
            <Link
              href="/login"
              className={buttonStyles({
                variant: "ghost",
                size: "lg",
                className: "text-white/80 hover:bg-white/10 hover:text-white sm:h-12 sm:px-7 sm:text-[15px]",
              })}
            >
              Đăng nhập
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
