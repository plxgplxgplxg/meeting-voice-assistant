import React from "react";
import { ChevronDown } from "lucide-react";
import { SectionHeading } from "./SectionHeading";
import { LANDING_FAQS } from "./landing-content";

/**
 * Frequently asked questions as native disclosure elements, so they work without JavaScript.
 *
 * @returns The FAQ section, anchored at ``#faq``.
 */
export function FaqSection() {
  return (
    <section id="faq" className="scroll-mt-16 bg-surface/70 px-4 py-14 sm:px-6 sm:py-24">
      <div className="mx-auto max-w-3xl">
        <SectionHeading eyebrow="Hỏi đáp" title="Câu hỏi thường gặp" />
        <div className="mt-8 divide-y divide-line rounded-2xl bg-white shadow-hairline sm:mt-12 sm:rounded-3xl">
          {LANDING_FAQS.map((item) => (
            <details key={item.question} className="group px-5 sm:px-7">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-4 text-[14px] font-medium text-ink marker:hidden sm:py-5 sm:text-base [&::-webkit-details-marker]:hidden">
                {item.question}
                <ChevronDown
                  aria-hidden="true"
                  className="h-4 w-4 shrink-0 text-ink-muted transition-transform group-open:rotate-180"
                />
              </summary>
              <p className="pb-4 text-[13px] leading-relaxed text-ink-muted sm:pb-5 sm:text-sm">{item.answer}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}
