import React from "react";
import { ArrowUp, Check, Play, Share2, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";
import { WaveBars } from "./WaveBars";

interface MockTurn {
  speaker: string;
  time: string;
  text: string;
  dot: string;
  hideOnMobile?: boolean;
  live?: boolean;
}

const TURNS: readonly MockTurn[] = [
  {
    speaker: "Minh",
    time: "00:12",
    dot: "bg-blue-500",
    text: "Chào cả nhóm, hôm nay mình chốt lại kế hoạch ra mắt dự án A trong quý bốn.",
  },
  {
    speaker: "Lan",
    time: "00:31",
    dot: "bg-emerald-500",
    text: "Bên thiết kế sẽ gửi bản hoàn thiện trước thứ Sáu, phần thanh toán cần thêm một vòng kiểm thử.",
  },
  {
    speaker: "Hùng",
    time: "00:58",
    dot: "bg-violet-500",
    text: "Mình nhận phần tích hợp VietQR, dự kiến xong trong hai tuần.",
    hideOnMobile: true,
  },
  {
    speaker: "Minh",
    time: "01:20",
    dot: "bg-blue-500",
    text: "Tốt, vậy chúng ta họp lại vào thứ Hai tuần sau",
    live: true,
  },
];

/**
 * Decorative product preview: a transcript with speakers, a playback strip and the AI assistant.
 *
 * Built from markup only, so it needs no image and stays sharp on every screen. It is hidden
 * from assistive technology because its text is sample data, not page content.
 *
 * @returns The mock window.
 */
export function ProductMockup() {
  return (
    <div
      aria-hidden="true"
      className="overflow-hidden rounded-2xl border border-line bg-white text-left shadow-float sm:rounded-3xl"
    >
      <div className="flex items-center justify-between gap-3 border-b border-line px-3.5 py-2.5 sm:px-5 sm:py-3.5">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="truncate text-[13px] font-medium text-ink sm:text-sm">Họp kế hoạch quý 4</span>
          <span className="shrink-0 rounded-full bg-success-soft px-2 py-0.5 text-[10px] font-medium text-success-ink sm:text-xs">
            Đã xong
          </span>
        </div>
        <span className="flex shrink-0 items-center gap-1.5 rounded-full bg-surface px-2.5 py-1 text-[11px] text-ink-soft sm:text-xs">
          <Share2 className="h-3 w-3" />
          Chia sẻ
        </span>
      </div>

      <div className="flex items-center gap-3 border-b border-line px-3.5 py-2.5 sm:px-5 sm:py-3">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-ink text-white sm:h-8 sm:w-8">
          <Play className="h-3 w-3 translate-x-[1px] fill-current" />
        </span>
        <WaveBars count={56} progress={0.38} className="h-6 flex-1 sm:h-7" animated />
        <span className="shrink-0 font-mono text-[10px] text-ink-muted sm:text-xs">
          01:20<span className="hidden sm:inline"> / 31:05</span>
        </span>
      </div>

      <div className="grid lg:grid-cols-[1.35fr_1fr]">
        <ul className="space-y-3 p-3.5 sm:space-y-4 sm:p-5">
          {TURNS.map((turn) => (
            <li
              key={`${turn.speaker}-${turn.time}`}
              className={cn("flex gap-2.5 sm:gap-3", turn.hideOnMobile && "hidden sm:flex")}
            >
              <span
                className={cn(
                  "mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[10px] font-medium text-white sm:h-7 sm:w-7 sm:text-xs",
                  turn.dot
                )}
              >
                {turn.speaker.charAt(0)}
              </span>
              <div className="min-w-0">
                <p className="flex items-center gap-2 text-[11px] sm:text-xs">
                  <span className="font-medium text-ink">{turn.speaker}</span>
                  <span className="font-mono text-ink-faint">{turn.time}</span>
                </p>
                <p className="mt-0.5 text-[12px] leading-relaxed text-ink-soft sm:text-[13px]">
                  {turn.text}
                  {turn.live && (
                    <span className="ml-0.5 inline-block h-3 w-[2px] translate-y-[2px] bg-ink motion-safe:animate-caret" />
                  )}
                </p>
              </div>
            </li>
          ))}
        </ul>

        <div className="flex flex-col gap-2.5 border-t border-line bg-surface/60 p-3.5 sm:p-5 lg:border-l lg:border-t-0">
          <p className="flex items-center gap-1.5 text-[11px] font-medium text-ink sm:text-xs">
            <Sparkles className="h-3.5 w-3.5" />
            Trợ lý
          </p>
          <p className="ml-auto max-w-[88%] rounded-2xl rounded-br-md bg-ink px-3 py-2 text-[12px] leading-relaxed text-white sm:text-[13px]">
            Đổi &quot;dự án A&quot; thành &quot;dự án Aurora&quot; ở mọi đoạn.
          </p>
          <div className="rounded-2xl rounded-bl-md bg-white p-3 shadow-hairline">
            <p className="text-[11px] font-medium text-ink sm:text-xs">Đề xuất sửa 6 đoạn</p>
            <p className="mt-2 rounded-md bg-danger-soft px-2 py-1 text-[11px] text-danger-ink line-through decoration-danger/50 sm:text-xs">
              ...ra mắt dự án A trong quý bốn
            </p>
            <p className="mt-1 rounded-md bg-success-soft px-2 py-1 text-[11px] text-success-ink sm:text-xs">
              ...ra mắt dự án Aurora trong quý bốn
            </p>
            <div className="mt-2.5 flex gap-2">
              <span className="inline-flex h-7 items-center gap-1 rounded-full bg-ink px-3 text-[11px] font-medium text-white sm:text-xs">
                <Check className="h-3 w-3" />
                Duyệt
              </span>
              <span className="inline-flex h-7 items-center rounded-full bg-surface px-3 text-[11px] text-ink-soft sm:text-xs">
                Bỏ qua
              </span>
            </div>
          </div>
          <div className="mt-auto flex items-center justify-between rounded-full bg-white px-3.5 py-2 text-[11px] text-ink-faint shadow-hairline sm:text-xs">
            Hỏi hoặc ra lệnh cho trợ lý
            <span className="flex h-5 w-5 items-center justify-center rounded-full bg-ink text-white">
              <ArrowUp className="h-3 w-3" />
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
