import React, { ReactNode } from "react";
import { cn } from "@/lib/utils";
import ClientBody from "@/components/ClientBody";
import { QueryProvider } from "@/lib/react-query";

interface LayoutProps {
  children: ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  return (
    <div className="min-h-screen flex flex-col bg-white text-gray-900 dark:bg-gray-900 dark:text-gray-100 font-sans">
      {/* Header */}
      <header className="bg-primary-500 text-white p-4 shadow-md flex items-center justify-between">
        <h1 className="text-xl font-bold select-none">Bible Reader Pro</h1>
        {/* Future space for nav or user profile */}
      </header>

      {/* Main content */}
      <main className="flex-grow max-w-6xl w-full mx-auto p-4 sm:p-8">
        {children}
      </main>

      {/* Footer */}
      <footer className="text-center py-4 opacity-70 text-sm select-none border-t border-gray-200 dark:border-gray-700">
        © 2025 Bible Reader Pro. All rights reserved.
      </footer>
    </div>
  );
}