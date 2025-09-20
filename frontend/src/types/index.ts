export interface BibleVerse {
    id: number;
    version: string;
    book: string;
    chapter: number;
    verse: number;
    text: string;
  }
  
  export interface BibleVersion {
    id: string;
    name: string;
    abbreviation: string;
    language: string;
    description: string;
  }
  
  export interface BibleBook {
    id: string;
    name: string;
    chapters: number;
    testament: 'Old' | 'New';
  }
  
  export interface SearchResult {
    verse: BibleVerse;
    relevance: number;
    highlights: string[];
  }
  
  export interface WebSource {
    title: string;
    url: string;
    snippet: string;
    source: 'google' | 'reddit' | 'youtube';
    relevance: number;
  }
  
  export interface ComprehensiveSearchResult {
    query: string;
    bibleResults: SearchResult[];
    webSources: WebSource[];
    aiSummary: string;
    totalResults: number;
  }
  
  export interface UserPreferences {
    preferredVersion: string;
    theme: 'light' | 'dark' | 'system';
    fontSize: 'small' | 'medium' | 'large';
    recentSearches: string[];
    bookmarks: BibleVerse[];
  }
  