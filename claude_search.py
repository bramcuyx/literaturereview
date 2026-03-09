"""
Claude-powered literature search and web scraping.
Uses Claude with function calling to search academic databases and extract paper content.
"""

import os
import json
from typing import List, Dict, Optional
from anthropic import Anthropic
from dotenv import load_dotenv


class ClaudeSearch:
    """Use Claude to search for and extract academic papers."""
    
    def __init__(self):
        load_dotenv()
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        
    def search_papers(self, topic: str, keywords: List[str], max_papers: int = 10) -> List[Dict]:
        """
        Use Claude to search for papers using academic APIs.
        Claude will use CrossRef, Semantic Scholar, arXiv APIs via function calling.
        """
        
        search_tools = [
            {
                "name": "search_crossref",
                "description": "Search CrossRef database for academic papers. Returns papers with DOI, title, authors, abstract, year, and URL.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "rows": {"type": "integer", "description": "Number of results (max 20)"}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "search_semantic_scholar",
                "description": "Search Semantic Scholar API for papers. Returns comprehensive paper metadata including abstracts.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "limit": {"type": "integer", "description": "Number of results (max 20)"}
                    },
                    "required": ["query"]
                }
            }
        ]
        
        # Create search prompt
        keywords_str = ", ".join(keywords)
        prompt = f"""You are a research assistant helping with a literature review on: {topic}

Keywords: {keywords_str}

Please search for the most relevant recent academic papers (from 2019 onwards) using the available search tools. 
For each paper found, ensure you get:
- Full title
- Authors
- Year
- DOI (if available)
- Full abstract (very important)
- URL to the paper

Search across multiple keywords and return up to {max_papers} highly relevant papers.
Focus on papers that have complete metadata, especially full abstracts."""

        messages = [{"role": "user", "content": prompt}]
        papers = []
        
        try:
            # Claude conversation loop with tool use
            for _ in range(5):  # Max 5 turns
                response = self.client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=4096,
                    tools=search_tools,
                    messages=messages
                )
                
                # Check if Claude wants to use tools
                tool_uses = [block for block in response.content if block.type == "tool_use"]
                
                if not tool_uses:
                    # No more tool uses, we're done
                    break
                
                # Add Claude's response to messages
                messages.append({"role": "assistant", "content": response.content})
                
                # Execute tools and collect results
                tool_results = []
                for tool_use in tool_uses:
                    tool_name = tool_use.name
                    tool_input = tool_use.input
                    
                    print(f"  Calling {tool_name} with query: {tool_input.get('query', '')[:50]}...")
                    
                    # Execute the tool
                    if tool_name == "search_crossref":
                        results = self._search_crossref_api(tool_input["query"], tool_input.get("rows", 10))
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_use.id,
                            "content": json.dumps(results)
                        })
                        papers.extend(results)
                    elif tool_name == "search_semantic_scholar":
                        results = self._search_semantic_scholar_api(tool_input["query"], tool_input.get("limit", 10))
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_use.id,
                            "content": json.dumps(results)
                        })
                        papers.extend(results)
                
                # Add tool results to messages
                messages.append({"role": "user", "content": tool_results})
            
        except Exception as e:
            print(f"Error in Claude search: {e}")
            import traceback
            traceback.print_exc()
        
        # Deduplicate by title
        seen_titles = set()
        unique_papers = []
        for paper in papers:
            title_lower = paper.get("title", "").lower()
            if title_lower and title_lower not in seen_titles:
                seen_titles.add(title_lower)
                unique_papers.append(paper)
        
        return unique_papers[:max_papers]
    
    def _search_crossref_api(self, query: str, rows: int = 10) -> List[Dict]:
        """Search CrossRef API directly."""
        import requests
        
        try:
            url = "https://api.crossref.org/works"
            params = {
                "query": query,
                "rows": min(rows, 20),
                "filter": "from-pub-date:2019"
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                papers = []
                
                for item in data.get("message", {}).get("items", []):
                    # Extract abstract
                    abstract = item.get("abstract", "")
                    if abstract:
                        # Clean XML tags
                        import re
                        abstract = re.sub(r'<[^>]+>', '', abstract)
                    
                    paper = {
                        "title": item.get("title", [""])[0],
                        "authors": [f"{a.get('given', '')} {a.get('family', '')}".strip() 
                                   for a in item.get("author", [])[:5]],
                        "year": item.get("published", {}).get("date-parts", [[None]])[0][0],
                        "doi": item.get("DOI"),
                        "abstract": abstract or "No abstract available",
                        "url": item.get("URL", f"https://doi.org/{item.get('DOI', '')}"),
                        "citations": item.get("is-referenced-by-count", 0),
                        "source": "CrossRef"
                    }
                    
                    if paper["title"]:
                        papers.append(paper)
                
                return papers
        except Exception as e:
            print(f"  CrossRef API error: {e}")
        
        return []
    
    def _search_semantic_scholar_api(self, query: str, limit: int = 10) -> List[Dict]:
        """Search Semantic Scholar API directly."""
        import requests
        import time
        
        try:
            url = "https://api.semanticscholar.org/graph/v1/paper/search"
            params = {
                "query": query,
                "fields": "title,authors,year,abstract,url,citationCount,externalIds",
                "limit": min(limit, 20),
                "year": "2019-"
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                papers = []
                
                for item in data.get("data", []):
                    # Get DOI from external IDs
                    doi = None
                    ext_ids = item.get("externalIds", {})
                    if ext_ids:
                        doi = ext_ids.get("DOI")
                    
                    paper = {
                        "title": item.get("title", ""),
                        "authors": [a.get("name", "") for a in item.get("authors", [])[:5]],
                        "year": item.get("year"),
                        "doi": doi,
                        "abstract": item.get("abstract", "No abstract available"),
                        "url": item.get("url", ""),
                        "citations": item.get("citationCount", 0),
                        "source": "Semantic Scholar"
                    }
                    
                    if paper["title"] and len(paper["abstract"]) > 100:
                        papers.append(paper)
                
                time.sleep(1)  # Rate limiting
                return papers
        except Exception as e:
            print(f"  Semantic Scholar API error: {e}")
        
        return []
    
    def extract_paper_content(self, url: str) -> Optional[str]:
        """Use Claude to extract full paper content from a URL."""
        
        prompt = f"""Please visit this academic paper URL and extract the full abstract:

{url}

Return just the abstract text, nothing else."""

        try:
            # For now, use the abstract fetcher we already have
            from abstract_fetcher import AbstractFetcher
            fetcher = AbstractFetcher()
            return fetcher.fetch_from_url(url)
        except Exception as e:
            print(f"  Error extracting content: {e}")
        
        return None
