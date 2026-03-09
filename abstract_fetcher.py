"""
Enhanced abstract fetcher using CrossRef API and web scraping.
"""

import requests
from bs4 import BeautifulSoup
from typing import Optional
import re
import time


class AbstractFetcher:
    """Fetch abstracts from DOIs via CrossRef API or URLs via scraping."""
    
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
        }
    
    def fetch_from_semantic_scholar(self, title: str) -> Optional[str]:
        """Fetch abstract from Semantic Scholar API using paper title."""
        if not title:
            return None
        
        try:
            # Semantic Scholar search API
            search_url = 'https://api.semanticscholar.org/graph/v1/paper/search'
            params = {
                'query': title,
                'fields': 'abstract,title',
                'limit': 1
            }
            
            response = requests.get(search_url, params=params, headers=self.headers, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('data') and len(data['data']) > 0:
                    paper = data['data'][0]
                    abstract = paper.get('abstract', '')
                    if abstract and len(abstract.strip()) > 100:
                        return abstract.strip()
            elif response.status_code == 429:
                print(f"  Semantic Scholar rate limit exceeded")
            else:
                print(f"  Semantic Scholar API returned status {response.status_code}")
                
        except Exception as e:
            print(f"  Semantic Scholar API error: {e}")
        
        return None
    
    def fetch_from_doi(self, doi: str) -> Optional[str]:
        """Fetch abstract from CrossRef API using DOI - most reliable method."""
        if not doi:
            return None
        
        try:
            # Clean DOI - remove URL prefixes
            doi = doi.strip()
            doi = doi.replace('https://doi.org/', '').replace('http://dx.doi.org/', '')
            doi = doi.replace('doi:', '')
            
            # CrossRef API endpoint
            url = f'https://api.crossref.org/works/{doi}'
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                abstract = data.get('message', {}).get('abstract', '')
                if abstract:
                    # CrossRef may return XML-tagged abstracts, clean them
                    abstract = re.sub(r'<jats:p[^>]*>', '', abstract)
                    abstract = re.sub(r'</jats:p>', '', abstract)
                    abstract = re.sub(r'<[^>]+>', '', abstract)  # Remove any remaining tags
                    return abstract.strip()
            elif response.status_code == 404:
                print(f"  DOI not found in CrossRef: {doi}")
            else:
                print(f"  CrossRef API returned status {response.status_code} for DOI: {doi}")
                
        except Exception as e:
            print(f"  CrossRef API error for DOI {doi}: {e}")
        
        return None
    
    def fetch_from_url(self, url: str) -> Optional[str]:
        """Fallback: fetch abstract by scraping URL (less reliable)."""
        if not url:
            return None
        
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout, allow_redirects=True)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Try common abstract selectors
            selectors = [
                'section.abstract',
                'div.abstract',
                'div[class*="abstract"]',
                'section[class*="abstract"]',
                'div#abstract',
                '.article-section__content',  # Some publishers
                'div.NLM_sec_level_1',  # PubMed Central style
            ]
            
            for selector in selectors:
                elem = soup.select_one(selector)
                if elem:
                    text = elem.get_text(strip=True, separator=' ')
                    # Remove "Abstract" heading if present
                    text = re.sub(r'^Abstract:?\s*', '', text, flags=re.IGNORECASE)
                    if len(text) > 100:  # Reasonable minimum for abstract
                        return text
            
            return None
            
        except Exception as e:
            print(f"  Error scraping URL {url[:60]}: {e}")
            return None
    
    def fetch_abstract(self, doi: str = None, url: str = None, title: str = None) -> Optional[str]:
        """
        Fetch abstract, trying multiple methods in order of reliability.
        
        Args:
            doi: Paper DOI (most reliable via CrossRef)
            title: Paper title (good via Semantic Scholar)
            url: Paper URL (least reliable, scraping)
            
        Returns:
            Abstract text or None
        """
        # Try DOI via CrossRef first - most reliable
        if doi:
            abstract = self.fetch_from_doi(doi)
            if abstract:
                return abstract
        
        # Try Semantic Scholar with title - good coverage
        if title:
            abstract = self.fetch_from_semantic_scholar(title)
            if abstract:
                return abstract
        
        # Fallback to URL scraping - least reliable
        if url:
            return self.fetch_from_url(url)
        
        return None
