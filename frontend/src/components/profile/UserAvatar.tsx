"use client";

import React, { useEffect, useState } from "react";
import { fetchStream } from "@/lib/api/client";

/** Display the user's image, or initials when an image is unavailable. */
export function UserAvatar({ name, url, size = "sm" }: { name: string; url?: string | null; size?: "sm" | "lg" }): React.JSX.Element {
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const [managed, setManaged] = useState<{ source: string; blob: string } | null>(null);
  useEffect(() => {
    if (!url?.startsWith("/users/me/avatar?")) return;
    const controller = new AbortController();
    let objectUrl: string | undefined;
    fetchStream(url, { signal: controller.signal })
      .then((response) => response.blob())
      .then((blob) => {
        if (controller.signal.aborted) return;
        objectUrl = URL.createObjectURL(blob);
        setManaged({ source: url, blob: objectUrl });
      })
      .catch(() => { if (!controller.signal.aborted) setFailedUrl(url); });
    return () => { controller.abort(); if (objectUrl) URL.revokeObjectURL(objectUrl); };
  }, [url]);
  const imageUrl = url?.startsWith("/users/me/avatar?") ? (managed?.source === url ? managed.blob : null) : url;
  const initials = name.trim().split(/\s+/).filter(Boolean).slice(-2).map((word) => word[0]).join("").toLocaleUpperCase() || "?";
  const dimensions = size === "lg" ? "h-16 w-16 text-lg" : "h-8 w-8 text-xs";
  return (
    <span className={`inline-flex shrink-0 items-center justify-center overflow-hidden rounded-full bg-ink font-semibold text-white ${dimensions}`} aria-hidden="true">
      {imageUrl && failedUrl !== url ? (
        // External profile images may come from an OAuth provider.
        // eslint-disable-next-line @next/next/no-img-element
        <img src={imageUrl} alt="" className="h-full w-full object-cover" onError={() => setFailedUrl(url ?? null)} />
      ) : initials}
    </span>
  );
}
