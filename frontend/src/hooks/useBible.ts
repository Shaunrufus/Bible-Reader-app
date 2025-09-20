import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import apiClient from '@/lib/api';
import { BibleVerse, BibleVersion, BibleBook, SearchResult, ComprehensiveSearchResult } from '@/types';

interface BibleSearchResult {
  verses: any[];
}

// Fetch Bible versions
export const useBibleVersions = () => {
  return useQuery({
    queryKey: ['bible-versions'],
    queryFn: async () => {
      const response = await apiClient.get<BibleVersion[]>('/api/versions');
      return response.data;
    },
    staleTime: 1000 * 60 * 60, // 1 hour
  });
};

// Fetch Bible books  
export const useBibleBooks = (version: string) => {
  return useQuery({
    queryKey: ['bible-books', version],
    queryFn: async () => {
      const response = await apiClient.get<BibleBook[]>(`/api/books?version=${version}`);
      return response.data;
    },
    enabled: !!version,
    staleTime: 1000 * 60 * 60, // 1 hour
  });
};

// Fetch chapter verses
export const useChapterVerses = (version: string, book: string, chapter: number) => {
  return useQuery({
    queryKey: ['chapter-verses', version, book, chapter],
    queryFn: async () => {
      try {
        const response = await apiClient.get(
          `/api/verses/${version}/${book}/${chapter}`
        );
        const data = response.data as any;
        const verses = (data?.verses || []).map((v: any) => ({
          id: v.verse_id ?? v.id,
          version,
          book,
          chapter,
          verse: v.verse_number ?? v.verse,
          text: v.text,
        })) as BibleVerse[];
        return verses;
      } catch (err: any) {
        // If chapter not found, try to load minimal data then retry
        if (err?.response?.status === 404) {
          try {
            await apiClient.post('/api/load-bible', { version, books: [book] });
            const retry = await apiClient.get(
              `/api/verses/${version}/${book}/${chapter}`
            );
            const rdata = retry.data as any;
            const verses = (rdata?.verses || []).map((v: any) => ({
              id: v.verse_id ?? v.id,
              version,
              book,
              chapter,
              verse: v.verse_number ?? v.verse,
              text: v.text,
            })) as BibleVerse[];
            return verses;
          } catch (e) {
            throw e;
          }
        }
        throw err;
      }
    },
    enabled: !!(version && book && chapter),
    staleTime: 1000 * 60 * 30, // 30 minutes
  });
};

// Bible search
export const useBibleSearch = () => {
  return useMutation({
    mutationFn: async ({ query, version }: { query: string; version?: string }) => {
      const response = await apiClient.get<SearchResult[]>('/api/search', {
        params: { q: query, version },
      });
      return response.data;
    },
  });
};

// Comprehensive search (Bible + Web + AI)
export const useComprehensiveSearch = () => {
  return useMutation({
    mutationFn: async ({ query }: { query: string }) => {
      try {
        // Try comprehensive search first with shorter timeout
        const response = await apiClient.post<ComprehensiveSearchResult>(
          '/api/comprehensive-search',
          null,
          { 
            params: { query },
            timeout: 10000 // 10 second timeout for comprehensive search
          }
        );
        return response.data;
      } catch (error: any) {
        console.warn('Comprehensive search failed, trying Bible search:', error.message);
        
        try {
          // Try simple Bible search with shorter timeout
          const bibleResponse = await apiClient.get<BibleSearchResult>(
            `/api/bible-search?query=${encodeURIComponent(query)}&max_results=10`,
            { timeout: 8000 } // 8 second timeout for Bible search
          );
          
          // Transform Bible search result to match comprehensive search format
          return {
            query,
            bibleResults: (bibleResponse.data.verses || []).map((verse: any) => ({
              verse: {
                id: verse.verse_id ?? verse.id,
                version: verse.version || 'KJV',
                book: verse.book_name || verse.book,
                chapter: verse.chapter,
                verse: verse.verse_number ?? verse.verse,
                text: verse.text,
              },
              relevance: verse.similarity_score || 0,
              highlights: []
            })),
            webSources: [],
            aiSummary: `Found ${bibleResponse.data.verses?.length || 0} relevant Bible verses.`,
            totalResults: bibleResponse.data.verses?.length || 0
          };
        } catch (bibleError: any) {
          console.warn('Bible search also failed, returning offline fallback:', bibleError.message);
          
          // Final fallback - return a basic response without backend
          return {
            query,
            bibleResults: [],
            webSources: [],
            aiSummary: `Search for "${query}" is temporarily unavailable. The backend services are experiencing issues. Please try again later or browse the Bible directly.`,
            totalResults: 0
          };
        }
      }
    },
  });
};
