"use client";

import React, { useEffect } from "react";
import { useSearchParams } from "next/navigation";
import { useBibleSearch, useComprehensiveSearch } from "@/hooks/useBible";
import Card from "@/components/ui/Card";
import { cn } from "@/lib/utils";

export default function SearchPage() {
  const params = useSearchParams();
  const query = params.get("q") ?? "";

  // Choose between simple Bible search and comprehensive search
  const bibleSearch = useBibleSearch();
  const compSearch = useComprehensiveSearch();

  // When query changes, trigger comprehensive search
  useEffect(() => {
    if (query) {
      compSearch.mutate({ query });
    }
  }, [query]);

  if (!query) {
    return <p className="p-4">Please enter a search query.</p>;
  }

  if (compSearch.isPending) {
    return <p className="p-4">Searching for “{query}”…</p>;
  }

  if (compSearch.isError) {
    return <p className="p-4">Error. Please try again.</p>;
  }

  const data = compSearch.data as any;

  return (
    <div className="container mx-auto p-4 sm:p-6">
      <h1 className="text-2xl sm:text-3xl font-semibold mb-4">
        Search results for “{query}”
      </h1>

      {/* AI Summary */}
      {(data?.aiSummary || data?.comprehensive_answer) && (
        <Card className="mb-6 bg-gray-50 dark:bg-gray-800">
          <h2 className="text-lg font-semibold mb-2">AI Summary</h2>
          <p className="text-gray-700 dark:text-gray-300">{data.aiSummary ?? data.comprehensive_answer}</p>
        </Card>
      )}

      {/* Bible Verse Results */}
      <section>
        <h2 className="text-xl font-semibold mb-3">Bible Verses</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {(data?.bibleResults ?? data?.bible_evidence?.verses ?? []).map((res: any, idx: number) => {
            const v = res.verse ?? res; // support either shape
            const key = v.id ?? v.verse_id ?? idx;
            const book = v.book ?? v.book_name;
            const chapter = v.chapter;
            const verseNo = v.verse ?? v.verse_number;
            const version = v.version ?? 'KJV';
            const text = v.text;
            return (
              <Card key={key} className="hover:shadow-lg transition">
                <p className="text-sm text-gray-500">
                  {book} {chapter}:{verseNo} ({version})
                </p>
                <p className="mt-2 text-gray-900 dark:text-gray-100">{text}</p>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Web Source Results */}
      <section className="mt-8">
        <h2 className="text-xl font-semibold mb-3">Web Sources</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {(data?.webSources ?? Object.values(data?.web_evidence ?? {}).flat() ?? []).map((src: any, idx: number) => (
            <Card key={idx} className="hover:shadow-lg transition">
              <a href={src.url} target="_blank" rel="noopener noreferrer" className="block">
                <h3 className="font-medium text-gray-800 dark:text-gray-200">{src.title ?? src.url}</h3>
                {src.snippet && (
                  <p className="mt-1 text-sm text-gray-600 dark:text-gray-400 line-clamp-3">{src.snippet}</p>
                )}
                {src.source && (
                  <p className="mt-2 text-xs text-gray-500">Source: {src.source}</p>
                )}
              </a>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}
