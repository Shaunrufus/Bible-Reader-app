import requests
import json
import os
from typing import List, Dict, Optional
from googlesearch import search
import logging

logger = logging.getLogger(__name__)

class WebSearchService:
    def __init__(self):
        self.google_api_key = os.getenv("GOOGLE_API_KEY")
        self.google_cse_id = os.getenv("GOOGLE_CSE_ID")
        
    def search_google(self, query: str, num_results: int = 5) -> List[Dict]:
        """Search Google for relevant results - optimized for speed"""
        try:
            # Using googlesearch-python (free, no API key needed)
            results = []
            search_results = search(query, num_results=num_results, sleep_interval=0.5)  # Faster
            
            for i, url in enumerate(search_results):
                try:
                    # Get page title and snippet with shorter timeout
                    response = requests.get(url, timeout=3, headers={  # Reduced timeout
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                    })
                    title = url  # Fallback title
                    snippet = ""
                    
                    if response.status_code == 200:
                        from bs4 import BeautifulSoup
                        soup = BeautifulSoup(response.text, 'html.parser')
                        title = soup.find('title').get_text() if soup.find('title') else url
                        # Get first paragraph or meta description
                        meta_desc = soup.find('meta', attrs={'name': 'description'})
                        if meta_desc:
                            snippet = meta_desc.get('content', '')[:150]  # Shorter snippet
                    
                    results.append({
                        'title': title,
                        'url': url,
                        'snippet': snippet,
                        'source': 'google',
                        'rank': i + 1
                    })
                except Exception as e:
                    logger.warning(f"Error processing URL {url}: {e}")
                    continue
                    
            return results
            
        except Exception as e:
            logger.error(f"Google search error: {e}")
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
