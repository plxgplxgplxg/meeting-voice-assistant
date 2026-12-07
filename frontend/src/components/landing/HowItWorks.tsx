import React from "react";
import { SectionHeading } from "./SectionHeading";
import { LANDING_STEPS } from "./landing-content";

/**
 * Three-step explanation of the workflow, from upload to sharing.
 *
 * @returns The process section, anchored at ``#how``.
 */
export function HowItWorks() {
  return (
    <section id="how" className="scroll-mt-16 bg-surface/70 px-4 py-14 sm:px-6 sm:py-24">
      <div className="mx-auto max-w-6xl">
        <SectionHeading eyebrow="Quy trình" title="Ba bước từ cuộc họp đến tài liệu" />
        <ol className="mt-8 grid gap-3 sm:mt-12 sm:gap-4 lg:grid-cols-3">
          {LANDING_STEPS.map((step, index) => (
            <li key={step.title} className="relative rounded-2xl bg-white p-5 shadow-hairline sm:rounded-3xl sm:p-7">
              <span className="flex h-8 w-8 items-center justify-center rounded-full bg-ink font-mono text-[13px] text-white">
                {index + 1}
              </span>
              <h3 className="mt-4 text-[17px] font-medium tracking-tight sm:text-xl">{step.title}</h3>
              <p className="mt-2 text-[13px] leading-relaxed text-ink-muted sm:text-sm">{step.description}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
