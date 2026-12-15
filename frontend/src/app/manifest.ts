import type { MetadataRoute } from "next";

/** Metadata used by browsers to install VoiceAssistant. */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "VoiceAssistant",
    short_name: "VoiceAssistant",
    start_url: "/home",
    display: "standalone",
    background_color: "#ffffff",
    theme_color: "#ffffff",
    icons: [
      { src: "/app-icon-192.png", type: "image/png", sizes: "192x192" },
      { src: "/app-icon-512.png", type: "image/png", sizes: "512x512" },
    ],
  };
}
