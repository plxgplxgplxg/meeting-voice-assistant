import type { Config } from "tailwindcss";

/**
 * Design tokens of the app.
 *
 * Palette, radii and shadows follow the ElevenLabs look: a warm off-white canvas, near-black
 * ink, stone neutrals, hairline borders and pill-shaped controls. Components consume these
 * tokens (never raw hex values) so the whole UI re-themes from this single file.
 */
const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/hooks/**/*.{js,ts,jsx,tsx}",
    "./src/lib/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-inter)", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
      colors: {
        canvas: "#fdfcfc",
        brand: {
          DEFAULT: "#0069a8",
          light: "#e3f2fe",
          hover: "#d5edff",
        },
        surface: {
          DEFAULT: "#f5f3f1",
          hover: "#ebe8e4",
        },
        ink: {
          DEFAULT: "#0f0f10",
          soft: "#44403b",
          muted: "#6b655d",
          faint: "#a59f97",
        },
        line: {
          DEFAULT: "#e5e2de",
          strong: "#d7d2cc",
        },
        danger: {
          DEFAULT: "#f41a2f",
          soft: "#fff1f2",
          line: "#fecdd3",
          ink: "#9f1239",
        },
        warning: {
          DEFAULT: "#d97706",
          soft: "#fff8eb",
          line: "#f7dca8",
          ink: "#7a4a05",
        },
        success: {
          DEFAULT: "#16a34a",
          soft: "#effaf2",
          line: "#bfe6cb",
          ink: "#14532d",
        },
        info: {
          DEFAULT: "#0a59d2",
          soft: "#eef4ff",
          line: "#c7dafc",
          ink: "#052f70",
        },
      },
      boxShadow: {
        hairline:
          "0 0 0 0.5px rgba(0,0,0,0.125), 0 1px 1px rgba(0,0,0,0.04), 0 2px 4px rgba(0,0,0,0.04)",
        "hairline-hover":
          "0 0 0 0.5px rgba(0,0,0,0.2), 0 1px 1px rgba(0,0,0,0.05), 0 4px 10px rgba(0,0,0,0.06)",
        float:
          "0 0 0 0.5px rgba(0,0,0,0.1), 0 2px 6px rgba(0,0,0,0.05), 0 12px 32px rgba(0,0,0,0.1)",
      },
      keyframes: {
        "fade-in": { from: { opacity: "0" }, to: { opacity: "1" } },
        "pop-in": {
          from: { opacity: "0", transform: "translateY(6px) scale(0.98)" },
          to: { opacity: "1", transform: "translateY(0) scale(1)" },
        },
        "slide-in-right": {
          from: { transform: "translateX(24px)", opacity: "0" },
          to: { transform: "translateX(0)", opacity: "1" },
        },
        wave: {
          "0%, 100%": { transform: "scaleY(0.35)" },
          "50%": { transform: "scaleY(1)" },
        },
        "fade-up": {
          from: { opacity: "0", transform: "translateY(14px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        drift: {
          "0%, 100%": { transform: "translate3d(0, 0, 0)" },
          "50%": { transform: "translate3d(0, -18px, 0)" },
        },
        caret: {
          "0%, 49%": { opacity: "1" },
          "50%, 100%": { opacity: "0" },
        },
      },
      animation: {
        "fade-in": "fade-in 140ms ease-out both",
        "pop-in": "pop-in 160ms cubic-bezier(0.16, 1, 0.3, 1) both",
        "slide-in-right": "slide-in-right 200ms cubic-bezier(0.16, 1, 0.3, 1) both",
        wave: "wave 1.2s ease-in-out infinite",
        "fade-up": "fade-up 700ms cubic-bezier(0.16, 1, 0.3, 1) both",
        drift: "drift 9s ease-in-out infinite",
        caret: "caret 1s steps(1) infinite",
      },
    },
  },
  plugins: [],
};
export default config;
