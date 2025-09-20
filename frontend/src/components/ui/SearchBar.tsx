"use client";

import React, { useState, useCallback, useRef } from "react";
import { Search, Mic, Sparkles, Book, MessageSquare } from "lucide-react";
import { useRouter } from "next/navigation";

interface SearchBarProps {
  placeholder?: string;
  onSearch?: (query: string) => void;
  className?: string;
}

export const SearchBar: React.FC<SearchBarProps> = ({
  placeholder = "Ask anything about the Bible...",
  onSearch,
  className = "",
}) => {
  const [query, setQuery] = useState("");
  const [isFocused, setIsFocused] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);

  const handleSearch = useCallback(() => {
    if (!query.trim()) return;
    if (onSearch) {
      onSearch(query);
    } else {
      router.push(`/search?q=${encodeURIComponent(query)}`);
    }
  }, [query, onSearch, router]);

  const startVoiceSearch = () => {
    if (!("webkitSpeechRecognition" in window)) {
      alert("Voice search not supported");
      return;
    }
    const recognition = new (window as any).webkitSpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = "en-US";
    setIsListening(true);
    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setQuery(transcript);
      handleSearch();
    };
    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);
    recognition.start();
  };

  return (
    <div className={`w-full max-w-md mx-auto ${className}`}>
      {/* Premium Search Container */}
      <div className={`
        relative bg-gradient-to-r from-white to-gray-50 dark:from-gray-800 dark:to-gray-900
        rounded-2xl p-1 transition-all duration-300
        ${isFocused ? 'shadow-glow-cyan ring-2 ring-primary-400' : 'shadow-card'}
      `}>
        <div className="flex items-center space-x-3 px-4 py-3">
          <div className="flex-shrink-0">
            <div className="w-10 h-10 bg-gradient-to-br from-primary-400 to-primary-600 rounded-xl flex items-center justify-center">
              <Search className="w-5 h-5 text-white" />
            </div>
          </div>
          
          <input
            ref={inputRef}
            type="text"
            placeholder={placeholder}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => setIsFocused(true)}
            onBlur={() => setIsFocused(false)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            className="flex-1 bg-transparent border-0 outline-0 text-gray-900 dark:text-gray-100 placeholder-gray-500 text-lg font-medium"
          />
          
          <div className="flex items-center space-x-2">
            <button
              onClick={startVoiceSearch}
              className={`
                w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-200
                ${isListening 
                  ? 'bg-gradient-to-br from-secondary-400 to-secondary-600 animate-pulse' 
                  : 'bg-gray-100 dark:bg-gray-700 hover:bg-gradient-to-br hover:from-secondary-400 hover:to-secondary-600'
                }
              `}
            >
              <Mic className={`w-5 h-5 ${isListening ? 'text-white' : 'text-gray-600 dark:text-gray-300'}`} />
            </button>
            
            <button
              onClick={handleSearch}
              className="w-10 h-10 bg-gradient-to-br from-primary-500 to-primary-600 rounded-xl flex items-center justify-center hover:shadow-glow-cyan transition-all duration-200"
            >
              <Sparkles className="w-5 h-5 text-white" />
            </button>
          </div>
        </div>
      </div>

      {/* Quick Action Cards */}
      <div className="grid grid-cols-2 gap-3 mt-4">
        <button
          type="button"
          onClick={() => router.push("/bible/KJV/Genesis/1")}
          className="bg-gradient-to-br from-primary-500 to-primary-600 rounded-xl p-4 text-white text-left hover:shadow-glow-cyan transition-all duration-200"
        >
          <Book className="w-6 h-6 mb-2" />
          <div className="font-semibold text-sm">Browse Bible</div>
          <div className="text-xs opacity-80">Read chapters</div>
        </button>
        
        <button
          type="button"
          onClick={handleSearch}
          className="bg-gradient-to-br from-secondary-500 to-secondary-600 rounded-xl p-4 text-white text-left hover:shadow-glow-orange transition-all duration-200"
        >
          <MessageSquare className="w-6 h-6 mb-2" />
          <div className="font-semibold text-sm">Ask AI</div>
          <div className="text-xs opacity-80">Get answers</div>
        </button>
      </div>
    </div>
  );
};

export default SearchBar;

