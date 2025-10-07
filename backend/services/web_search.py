import requests
import json
import os
from typing import List, Dict, Optional
import logging

# Optional import for local/dev; on Lambda we avoid this dependency to keep the
# package small and costs low. We'll provide a simple HTTP-based fallback.
try:
    from googlesearch import search  # type: ignore
    _HAVE_GOOGLESEARCH = True
except Exception:
    _HAVE_GOOGLESEARCH = False

logger = logging.getLogger(__name__)

class WebSearchService:
    def __init__(self):
        self.google_api_key = os.getenv("GOOGLE_API_KEY")
        self.google_cse_id = os.getenv("GOOGLE_CSE_ID")
        
    def search_google(self, query: str, num_results: int = 5) -> List[Dict]:
        """Search Google results via minimal dependencies.
        Order of strategies:
          1) Google CSE JSON API if GOOGLE_API_KEY and GOOGLE_CSE_ID are set
          2) googlesearch (local/dev only)
          3) DuckDuckGo lite HTML (no bs4, simple regex)
        """
        try:
            # 1) Google Custom Search JSON API (recommended for Lambda)
            if self.google_api_key and self.google_cse_id:
                api_url = "https://www.googleapis.com/customsearch/v1"
                params = {
                    "key": self.google_api_key,
                    "cx": self.google_cse_id,
                    "q": query,
                    "num": max(1, min(num_results, 10)),
                    "safe": "active",
                }
                r = requests.get(api_url, params=params, timeout=6)
                if r.status_code != 200:
                    logger.warning(f"CSE API non-200: {r.status_code}")
                    return []
                data = r.json()
                items = data.get("items", []) or []
                results: List[Dict] = []
                for i, item in enumerate(items[:num_results]):
                    results.append({
                        "title": item.get("title", ""),
                        "url": item.get("link", ""),
                        "snippet": (item.get("snippet", "") or "")[:200],
                        "source": "google_cse",
                        "rank": i + 1,
                    })
                return results

            # 2) googlesearch for local/dev
            if _HAVE_GOOGLESEARCH:
                results = []
                search_results = search(query, num_results=num_results, sleep_interval=0.5)
                for i, url in enumerate(search_results):
                    results.append({
                        'title': url,
                        'url': url,
                        'snippet': '',
                        'source': 'google',
                        'rank': i + 1
                    })
                return results

            # 3) DuckDuckGo lite HTML using simple regex to avoid bs4 dependency
            ddg_url = "https://duckduckgo.com/html/"
            headers = {'User-Agent': 'Mozilla/5.0 (compatible; BibleReaderPro/1.0)'}
            resp = requests.post(ddg_url, data={"q": query}, headers=headers, timeout=6)
            if resp.status_code != 200:
                return []
            import re
            # Extract result links from anchors with class result__a
            links = re.findall(r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', resp.text, re.IGNORECASE)
            results: List[Dict] = []
            for i, (url, title_html) in enumerate(links[:num_results]):
                # Strip tags from title
                title = re.sub('<[^<]+?>', '', title_html)
                results.append({
                    'title': title or url,
                    'url': url,
                    'snippet': '',
                    'source': 'duckduckgo',
                    'rank': i + 1
                })
            return results
        except Exception as e:
            logger.error(f"Web search error: {e}")
            return []
    
    def search_reddit(self, query: str, num_results: int = 3) -> List[Dict]:
        """Search Reddit for discussions - optimized for speed"""
        try:
            # Using Reddit's JSON API (no auth needed for public posts)
            search_url = f"https://www.reddit.com/search.json?q={query}&limit={num_results}"
            headers = {'User-Agent': 'BibleReaderPro/1.0'}
            
            response = requests.get(search_url, headers=headers, timeout=5)  # Reduced timeout
            if response.status_code != 200:
                return []
            
            data = response.json()
            results = []
            
            for post in data.get('data', {}).get('children', []):
                post_data = post.get('data', {})
                results.append({
                    'title': post_data.get('title', ''),
                    'url': f"https://reddit.com{post_data.get('permalink', '')}",
                    'snippet': post_data.get('selftext', '')[:150],  # Shorter snippet
                    'source': 'reddit',
                    'subreddit': post_data.get('subreddit', ''),
                    'score': post_data.get('score', 0)
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Reddit search error: {e}")
            return []
    
    def search_youtube(self, query: str, num_results: int = 3) -> List[Dict]:
        """Search YouTube for relevant videos"""
        try:
            from youtubesearchpython import VideosSearch
            
            videos_search = VideosSearch(query, limit=num_results)
            results = videos_search.result()
            
            video_results = []
            for video in results.get('result', []):
                video_results.append({
                    'title': video.get('title', ''),
                    'url': video.get('link', ''),
                    'snippet': video.get('descriptionSnippet', [{}])[0].get('text', '') if video.get('descriptionSnippet') else '',
                    'source': 'youtube',
                    'duration': video.get('duration', ''),
                    'views': video.get('viewCount', {}).get('text', ''),
                    'channel': video.get('channel', {}).get('name', '')
                })
            
            return video_results
            
        except Exception as e:
            logger.error(f"YouTube search error: {e}")
            return []
    
    def comprehensive_web_search(self, query: str) -> Dict:
        """Search across multiple platforms"""
        return {
            'google_results': self.search_google(query, 5),
            'reddit_results': self.search_reddit(query, 3),
            'youtube_results': self.search_youtube(query, 3),
            'query': query
        }
