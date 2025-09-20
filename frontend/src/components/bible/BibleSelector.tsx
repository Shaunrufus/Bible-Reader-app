"use client";

import React, { useState, useEffect, useMemo } from "react";
import { useRouter } from "next/navigation";
import { Book, ChevronDown } from "lucide-react";

interface BibleBook {
  name: string;
  chapters_count: number;
}

interface BibleSelectorProps {
  className?: string;
}

export default function BibleSelector({ className = "" }: BibleSelectorProps) {
  const [version, setVersion] = useState("KJV");
  const [book, setBook] = useState("Genesis");
  const [chapter, setChapter] = useState(1);
  const [books, setBooks] = useState<BibleBook[]>([]);
  const [loading, setLoading] = useState(false);
  const [bookQuery, setBookQuery] = useState("");
  const [isBookOpen, setIsBookOpen] = useState(false);
  const router = useRouter();

  const versions = ["KJV", "ESV", "NIV", "NASB"];

  // All 66 books fallback (with chapters count)
  const DEFAULT_BOOKS: BibleBook[] = [
    { name: "Genesis", chapters_count: 50 },
    { name: "Exodus", chapters_count: 40 },
    { name: "Leviticus", chapters_count: 27 },
    { name: "Numbers", chapters_count: 36 },
    { name: "Deuteronomy", chapters_count: 34 },
    { name: "Joshua", chapters_count: 24 },
    { name: "Judges", chapters_count: 21 },
    { name: "Ruth", chapters_count: 4 },
    { name: "1 Samuel", chapters_count: 31 },
    { name: "2 Samuel", chapters_count: 24 },
    { name: "1 Kings", chapters_count: 22 },
    { name: "2 Kings", chapters_count: 25 },
    { name: "1 Chronicles", chapters_count: 29 },
    { name: "2 Chronicles", chapters_count: 36 },
    { name: "Ezra", chapters_count: 10 },
    { name: "Nehemiah", chapters_count: 13 },
    { name: "Esther", chapters_count: 10 },
    { name: "Job", chapters_count: 42 },
    { name: "Psalms", chapters_count: 150 },
    { name: "Proverbs", chapters_count: 31 },
    { name: "Ecclesiastes", chapters_count: 12 },
    { name: "Song of Solomon", chapters_count: 8 },
    { name: "Isaiah", chapters_count: 66 },
    { name: "Jeremiah", chapters_count: 52 },
    { name: "Lamentations", chapters_count: 5 },
    { name: "Ezekiel", chapters_count: 48 },
    { name: "Daniel", chapters_count: 12 },
    { name: "Hosea", chapters_count: 14 },
    { name: "Joel", chapters_count: 3 },
    { name: "Amos", chapters_count: 9 },
    { name: "Obadiah", chapters_count: 1 },
    { name: "Jonah", chapters_count: 4 },
    { name: "Micah", chapters_count: 7 },
    { name: "Nahum", chapters_count: 3 },
    { name: "Habakkuk", chapters_count: 3 },
    { name: "Zephaniah", chapters_count: 3 },
    { name: "Haggai", chapters_count: 2 },
    { name: "Zechariah", chapters_count: 14 },
    { name: "Malachi", chapters_count: 4 },
    { name: "Matthew", chapters_count: 28 },
    { name: "Mark", chapters_count: 16 },
    { name: "Luke", chapters_count: 24 },
    { name: "John", chapters_count: 21 },
    { name: "Acts", chapters_count: 28 },
    { name: "Romans", chapters_count: 16 },
    { name: "1 Corinthians", chapters_count: 16 },
    { name: "2 Corinthians", chapters_count: 13 },
    { name: "Galatians", chapters_count: 6 },
    { name: "Ephesians", chapters_count: 6 },
    { name: "Philippians", chapters_count: 4 },
    { name: "Colossians", chapters_count: 4 },
    { name: "1 Thessalonians", chapters_count: 5 },
    { name: "2 Thessalonians", chapters_count: 3 },
    { name: "1 Timothy", chapters_count: 6 },
    { name: "2 Timothy", chapters_count: 4 },
    { name: "Titus", chapters_count: 3 },
    { name: "Philemon", chapters_count: 1 },
    { name: "Hebrews", chapters_count: 13 },
    { name: "James", chapters_count: 5 },
    { name: "1 Peter", chapters_count: 5 },
    { name: "2 Peter", chapters_count: 3 },
    { name: "1 John", chapters_count: 5 },
    { name: "2 John", chapters_count: 1 },
    { name: "3 John", chapters_count: 1 },
    { name: "Jude", chapters_count: 1 },
    { name: "Revelation", chapters_count: 22 },
  ];

  // Load books when version changes
  useEffect(() => {
    const loadBooks = async () => {
      setLoading(true);
      try {
        const response = await fetch(`/api/books?version=${version}`);
        const data = await response.json();
        const apiBooks: BibleBook[] = data?.books ?? [];
        const finalBooks = (apiBooks && apiBooks.length > 0) ? apiBooks : DEFAULT_BOOKS;
        setBooks(finalBooks);
        // Reset to first book and chapter when version changes
        if (finalBooks.length > 0) {
          setBook(finalBooks[0].name);
          setChapter(1);
        }
      } catch (error) {
        console.error("Failed to load books:", error);
        // Fallback to all 66 books
        setBooks(DEFAULT_BOOKS);
        setBook("Genesis");
        setChapter(1);
      } finally {
        setLoading(false);
      }
    };

    loadBooks();
  }, [version]);

  // Update chapter when book changes
  useEffect(() => {
    const selectedBook = books.find(b => b.name === book);
    if (selectedBook && chapter > selectedBook.chapters_count) {
      setChapter(1);
    }
  }, [book, books, chapter]);

  const handleBrowse = () => {
    router.push(`/bible/${version}/${book}/${chapter}`);
  };

  const selectedBook = books.find(b => b.name === book);
  const maxChapters = selectedBook?.chapters_count || 1;
  const filteredBooks = useMemo(() => {
    const q = bookQuery.trim().toLowerCase();
    if (!q) return books;
    return books.filter(b => b.name.toLowerCase().includes(q));
  }, [bookQuery, books]);

  return (
    <div className={`${className}`}>
      <div className="space-y-3">
        {/* Version Selector */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Version
          </label>
          <select
            value={version}
            onChange={(e) => setVersion(e.target.value)}
            className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-brand-cyan-500 focus:border-transparent"
          >
            {versions.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>
        </div>

        {/* Book Selector (searchable, scrollable) */}
        <div className="relative">
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Book
          </label>
          <div
            className="w-full"
          >
            <input
              type="text"
              value={bookQuery || book}
              onChange={(e) => { setBookQuery(e.target.value); setIsBookOpen(true); }}
              onFocus={() => setIsBookOpen(true)}
              placeholder="Search book..."
              className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-brand-cyan-500 focus:border-transparent"
            />
            {isBookOpen && (
              <div
                className="absolute z-10 mt-1 w-full bg-white dark:bg-gray-700 border border-gray-200 dark:border-gray-600 rounded-lg shadow-lg max-h-56 overflow-y-auto"
                onMouseLeave={() => setIsBookOpen(false)}
              >
                {filteredBooks.map((b) => (
                  <button
                    key={b.name}
                    type="button"
                    onClick={() => { setBook(b.name); setBookQuery(b.name); setIsBookOpen(false); setChapter(1); }}
                    className={`w-full text-left px-3 py-2 hover:bg-gray-100 dark:hover:bg-gray-600 ${b.name === book ? 'bg-gray-50 dark:bg-gray-600' : ''}`}
                  >
                    {b.name}
                  </button>
                ))}
                {filteredBooks.length === 0 && (
                  <div className="px-3 py-2 text-sm text-gray-500">No matches</div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Chapter Selector */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Chapter
          </label>
          <select
            value={chapter}
            onChange={(e) => setChapter(parseInt(e.target.value))}
            className="w-full p-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-brand-cyan-500 focus:border-transparent"
          >
            {Array.from({ length: maxChapters }, (_, i) => i + 1).map((ch) => (
              <option key={ch} value={ch}>
                Chapter {ch}
              </option>
            ))}
          </select>
        </div>

        {/* Browse Button */}
        <button
          onClick={handleBrowse}
          className="w-full bg-gradient-to-r from-brand-cyan-500 to-brand-cyan-600 text-white py-2 px-3 rounded-lg font-medium hover:from-brand-cyan-600 hover:to-brand-cyan-700 transition-all duration-200 flex items-center justify-center text-sm"
        >
          <Book className="w-4 h-4 mr-2" />
          Read {book} {chapter}
        </button>
      </div>
    </div>
  );
}
