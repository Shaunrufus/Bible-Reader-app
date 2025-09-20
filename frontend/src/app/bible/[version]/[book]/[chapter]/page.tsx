"use client";

import React from "react";
import { useParams } from "next/navigation";
import { useChapterVerses } from "@/hooks/useBible";
import Card from "@/components/ui/Card";
import { formatBibleReference } from "@/lib/utils";

export default function ChapterPage() {
  const params = useParams() as {
    version: string;
    book: string;
    chapter: string;
  };

  const { version, book, chapter } = params;
  const chapterNum = parseInt(chapter, 10);

  const { data: verses, isLoading, isError } = useChapterVerses(
    version,
    book,
    chapterNum
  );

  if (isLoading) {
    return <p>Loading Chapter...</p>;
  }

  if (isError || !verses) {
    return <p>Error loading chapter. Please try again.</p>;
  }

  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold">
        {formatBibleReference(book, chapterNum)} ({version})
      </h2>
      <div className="grid gap-4">
        {verses.map((verse) => (
          <Card key={verse.id}>
            <p className="font-semibold">{verse.verse}.</p>
            <p>{verse.text}</p>
          </Card>
        ))}
      </div>
    </div>
  );
}
