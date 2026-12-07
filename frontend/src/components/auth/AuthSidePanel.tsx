import React from "react";
import Link from "next/link";
import { Check, Sparkles } from "lucide-react";
import { WaveBars } from "@/components/landing/WaveBars";

const HIGHLIGHTS: readonly string[] = [
  "Phiên âm tiếng Việt, tách theo người nói",
  "Tóm tắt và việc cần làm tự động",
  "Trợ lý AI sửa transcript, bạn duyệt",
];

/**
 * Dark brand panel shown beside the auth forms from the ``lg`` breakpoint.
 *
 * It repeats the landing page's visual language: ink background, soft colour washes, an
 * animated waveform and a small preview of the assistant.
 *
 * @returns The side panel.
 */
export function AuthSidePanel() {
  return (
    <aside className="relative isolate hidden flex-col justify-between overflow-hidden bg-ink p-10 text-white lg:flex xl:p-14">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute -right-24 -top-20 h-96 w-96 rounded-full bg-sky-400/20 blur-3xl motion-safe:animate-drift" />
        <div
          className="absolute -bottom-24 left-10 h-96 w-96 rounded-full bg-violet-400/20 blur-3xl motion-safe:animate-drift"
          style={{ animationDelay: "-4s" }}
        />
      </div>

      <Link href="/" aria-label="VoiceAssistant, về trang chủ" className="flex w-fit items-center gap-2">
        <span aria-hidden="true" className="flex h-5 items-center gap-[3px]">
          <i className="h-full w-[3px] rounded-full bg-white" />
          <i className="h-full w-[3px] rounded-full bg-white" />
        </span>
        <span className="text-[17px] font-semibold tracking-tight">VoiceAssistant</span>
      </Link>

      <div>
        <h2 className="max-w-md text-balance text-4xl font-light leading-[1.15] tracking-tight xl:text-5xl">
          Mọi cuộc họp, một bản ghi rõ ràng
        </h2>
        <ul className="mt-8 space-y-3 text-sm text-white/75">
          {HIGHLIGHTS.map((item) => (
            <li key={item} className="flex items-center gap-2.5">
              <span className="flex h-5 w-5 items-center justify-center rounded-full bg-white/10">
                <Check aria-hidden="true" className="h-3 w-3" />
              </span>
              {item}
            </li>
          ))}
        </ul>
      </div>

      <div
        aria-hidden="true"
        className="max-w-md rounded-2xl border border-white/10 bg-white/[0.06] p-4 backdrop-blur"
      >
        <WaveBars
          count={48}
          className="h-8"
          activeClassName="bg-white"
          idleClassName="bg-white/30"
          progress={0.6}
          animated
        />
        <p className="mt-3 text-[13px] leading-relaxed text-white/80">
          <span className="font-medium text-white">Lan</span> Bên thiết kế sẽ gửi bản hoàn thiện trước thứ Sáu.
        </p>
        <p className="mt-3 flex items-center gap-1.5 rounded-xl bg-white/10 px-3 py-2 text-xs text-white/85">
          <Sparkles className="h-3.5 w-3.5" />
          Trợ lý đề xuất sửa 6 đoạn, chờ bạn duyệt
        </p>
      </div>
    </aside>
  );
}
