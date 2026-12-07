import React from "react";
import { Check, Copy, FileText, Folder, Link2, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";
import { SectionHeading } from "./SectionHeading";

interface FeatureCardProps {
  title: string;
  description: string;
  dark?: boolean;
  className?: string;
  children: React.ReactNode;
}

function FeatureCard({ title, description, dark = false, className, children }: FeatureCardProps) {
  return (
    <article
      className={cn(
        "flex flex-col overflow-hidden rounded-2xl p-5 sm:rounded-3xl sm:p-7",
        dark ? "bg-ink text-white" : "bg-white shadow-hairline",
        className
      )}
    >
      <h3 className="text-[17px] font-medium leading-snug tracking-tight sm:text-xl">{title}</h3>
      <p className={cn("mt-2 text-[13px] leading-relaxed sm:text-sm", dark ? "text-white/65" : "text-ink-muted")}>
        {description}
      </p>
      <div aria-hidden="true" className="mt-5 flex-1 sm:mt-6">
        {children}
      </div>
    </article>
  );
}

const LANES: readonly { name: string; dot: string; bar: string; blocks: readonly [number, number][] }[] = [
  { name: "Minh", dot: "bg-blue-500", bar: "bg-blue-500", blocks: [[0, 22], [46, 14], [78, 18]] },
  { name: "Lan", dot: "bg-emerald-500", bar: "bg-emerald-500", blocks: [[24, 20], [62, 12]] },
  { name: "Hùng", dot: "bg-violet-500", bar: "bg-violet-500", blocks: [[10, 8], [38, 6], [64, 14]] },
];

function SpeakerTimeline() {
  return (
    <div className="space-y-2.5 rounded-xl bg-surface p-3.5 sm:p-4">
      {LANES.map((lane) => (
        <div key={lane.name} className="flex items-center gap-3">
          <span className="flex w-14 shrink-0 items-center gap-1.5 text-[11px] text-ink-soft sm:w-16 sm:text-xs">
            <i className={cn("h-2 w-2 rounded-full", lane.dot)} />
            {lane.name}
          </span>
          <div className="relative h-4 flex-1 rounded-full bg-black/[0.04] sm:h-5">
            {lane.blocks.map(([start, width]) => (
              <i
                key={start}
                className={cn("absolute top-0 h-full rounded-full opacity-90", lane.bar)}
                style={{ left: `${start}%`, width: `${width}%` }}
              />
            ))}
          </div>
        </div>
      ))}
      <div className="flex justify-between pl-[68px] font-mono text-[10px] text-ink-faint sm:pl-[76px]">
        <span>00:00</span>
        <span>15:30</span>
        <span>31:05</span>
      </div>
    </div>
  );
}

const TASKS: readonly { text: string; owner: string; done: boolean }[] = [
  { text: "Gửi bản thiết kế hoàn thiện", owner: "Lan", done: true },
  { text: "Tích hợp thanh toán VietQR", owner: "Hùng", done: false },
  { text: "Họp rà soát thứ Hai", owner: "Minh", done: false },
];

function SummaryPreview() {
  return (
    <div className="space-y-3 rounded-xl bg-surface p-3.5 sm:p-4">
      <div>
        <p className="text-[11px] font-medium uppercase tracking-wider text-ink-faint">Tóm tắt</p>
        <p className="mt-1 text-[12px] leading-relaxed text-ink-soft sm:text-[13px]">
          Nhóm thống nhất lịch ra mắt dự án trong quý bốn, thiết kế bàn giao trước thứ Sáu.
        </p>
      </div>
      <ul className="space-y-1.5">
        {TASKS.map((task) => (
          <li key={task.text} className="flex items-center gap-2 rounded-lg bg-white px-2.5 py-1.5 shadow-hairline">
            <span
              className={cn(
                "flex h-4 w-4 shrink-0 items-center justify-center rounded-full border",
                task.done ? "border-ink bg-ink text-white" : "border-line-strong"
              )}
            >
              {task.done && <Check className="h-2.5 w-2.5" />}
            </span>
            <span className={cn("min-w-0 flex-1 truncate text-[12px] text-ink sm:text-[13px]", task.done && "text-ink-faint line-through")}>
              {task.text}
            </span>
            <span className="shrink-0 rounded-full bg-surface px-2 py-0.5 text-[10px] text-ink-soft sm:text-[11px]">{task.owner}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function AssistantPreview() {
  return (
    <div className="space-y-2.5 rounded-xl bg-white/[0.06] p-3.5 sm:p-4">
      <p className="ml-auto w-fit max-w-[90%] rounded-2xl rounded-br-md bg-white px-3 py-2 text-[12px] text-ink sm:text-[13px]">
        Sửa lỗi chính tả tên riêng trong toàn bộ bản ghi.
      </p>
      <div className="rounded-2xl rounded-bl-md bg-white/10 p-3">
        <p className="flex items-center gap-1.5 text-[11px] font-medium text-white sm:text-xs">
          <Sparkles className="h-3.5 w-3.5" />
          Chờ bạn duyệt: 4 đoạn
        </p>
        <p className="mt-2 rounded-md bg-rose-500/15 px-2 py-1 text-[11px] text-rose-200 line-through sm:text-xs">anh Hưng</p>
        <p className="mt-1 rounded-md bg-emerald-500/15 px-2 py-1 text-[11px] text-emerald-200 sm:text-xs">anh Hùng</p>
        <div className="mt-2.5 flex gap-2">
          <span className="inline-flex h-7 items-center rounded-full bg-white px-3 text-[11px] font-medium text-ink sm:text-xs">Duyệt</span>
          <span className="inline-flex h-7 items-center rounded-full bg-white/10 px-3 text-[11px] text-white/75 sm:text-xs">Hoàn tác</span>
        </div>
      </div>
    </div>
  );
}

function ShareProjectPreview() {
  return (
    <div className="space-y-2.5 rounded-xl bg-surface p-3.5 sm:p-4">
      <div className="flex items-center gap-2 rounded-lg bg-white px-2.5 py-2 shadow-hairline">
        <Link2 className="h-3.5 w-3.5 shrink-0 text-ink-muted" />
        <span className="min-w-0 flex-1 truncate font-mono text-[11px] text-ink-soft sm:text-xs">voiceassistant.app/meetings/q4-...</span>
        <span className="shrink-0 rounded-full bg-surface px-2 py-0.5 text-[10px] text-ink-soft sm:text-[11px]">Chỉ xem</span>
        <Copy className="h-3.5 w-3.5 shrink-0 text-ink-muted" />
      </div>
      <div className="flex flex-wrap gap-1.5">
        {["Sản phẩm Aurora", "Khách hàng", "Nhân sự"].map((name, index) => (
          <span
            key={name}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] sm:text-xs",
              index === 0 ? "bg-ink text-white" : "bg-white text-ink-soft shadow-hairline"
            )}
          >
            <Folder className="h-3 w-3" />
            {name}
          </span>
        ))}
      </div>
    </div>
  );
}

const EXPORTS: readonly { label: string; hint: string }[] = [
  { label: "Word", hint: ".docx" },
  { label: "Biên bản", hint: "Word" },
  { label: "SRS", hint: "Đặc tả yêu cầu" },
  { label: "Phụ đề", hint: "SRT, VTT" },
  { label: "Văn bản", hint: "TXT, JSON" },
];

function ExportPreview() {
  return (
    <div className="flex flex-wrap gap-2">
      {EXPORTS.map((item) => (
        <span
          key={item.label}
          className="inline-flex items-center gap-2 rounded-xl bg-surface px-3 py-2 text-[12px] text-ink sm:text-[13px]"
        >
          <FileText className="h-3.5 w-3.5 text-ink-muted" />
          <span className="font-medium">{item.label}</span>
          <span className="text-ink-faint">{item.hint}</span>
        </span>
      ))}
    </div>
  );
}

/**
 * Bento grid presenting the five product capabilities, each with a CSS-only preview.
 *
 * @returns The features section, anchored at ``#features``.
 */
export function FeatureSection() {
  return (
    <section id="features" className="scroll-mt-16 px-4 py-14 sm:px-6 sm:py-24">
      <div className="mx-auto max-w-6xl">
        <SectionHeading
          eyebrow="Tính năng"
          title="Mọi thứ sau cuộc họp, gói gọn trong một nơi"
          description="Từ file âm thanh thô đến tài liệu sẵn sàng gửi đi."
        />
        <div className="mt-8 grid gap-3 sm:mt-12 sm:gap-4 md:grid-cols-2 lg:grid-cols-6">
          <FeatureCard
            className="md:col-span-2 lg:col-span-4"
            title="Phiên âm tiếng Việt, tách theo người nói"
            description="Nhận diện từng người nói, gắn mốc thời gian và nghe lại đúng đoạn chỉ với một lần nhấp."
          >
            <SpeakerTimeline />
          </FeatureCard>
          <FeatureCard
            className="lg:col-span-2"
            title="Tóm tắt và việc cần làm"
            description="Ý chính, quyết định và đầu việc được rút ra tự động sau mỗi cuộc họp."
          >
            <SummaryPreview />
          </FeatureCard>
          <FeatureCard
            dark
            className="lg:col-span-3"
            title="Trợ lý AI sửa transcript, bạn duyệt"
            description="Ra lệnh bằng tiếng Việt. Trợ lý đề xuất thay đổi, bạn xem trước rồi mới áp dụng, có lịch sử để hoàn tác."
          >
            <AssistantPreview />
          </FeatureCard>
          <FeatureCard
            className="lg:col-span-3"
            title="Chia sẻ và quản lý theo dự án"
            description="Gom bản ghi vào dự án, gửi liên kết với quyền xem hoặc chỉnh sửa và thu hồi bất cứ lúc nào."
          >
            <ShareProjectPreview />
          </FeatureCard>
          <FeatureCard
            className="md:col-span-2 lg:col-span-6"
            title="Xuất Word, biên bản và tài liệu SRS"
            description="Tạo biên bản họp, đặc tả yêu cầu (SRS) và phụ đề từ nội dung cuộc họp, tải về dưới dạng Word hoặc văn bản."
          >
            <ExportPreview />
          </FeatureCard>
        </div>
      </div>
    </section>
  );
}
