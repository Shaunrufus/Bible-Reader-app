// src/components/ClientBody.tsx
"use client";
import React, { useEffect } from "react";

export default function ClientBody({ children }: { children: React.ReactNode }) {
  useEffect(() => {
    document.body.removeAttribute("data-new-gr-c-s-check-loaded");
    document.body.removeAttribute("data-gr-ext-installed");
  }, []);

  return <>{children}</>;
}
