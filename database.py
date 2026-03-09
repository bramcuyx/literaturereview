"""
Database module for tracking reviewed papers.
Uses a simple JSON file to store paper information and prevent duplicates.
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional


class PaperDatabase:
    def __init__(self, db_path: str = "data/papers.json"):
        self.db_path = db_path
        self._ensure_db_exists()
    
    def _ensure_db_exists(self):
        """Create database file and directory if they don't exist."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        if not os.path.exists(self.db_path):
            self._save_data({"papers": [], "last_review": None})
    
    def _load_data(self) -> Dict:
        """Load data from JSON file."""
        with open(self.db_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _save_data(self, data: Dict):
        """Save data to JSON file."""
        with open(self.db_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def is_new_paper(self, title: str, authors: List[str] = None) -> bool:
        """Check if a paper is new (not in database)."""
        data = self._load_data()
        
        # Normalize title for comparison
        normalized_title = title.lower().strip()
        
        for paper in data["papers"]:
            if paper["title"].lower().strip() == normalized_title:
                return False
        
        return True
    
    def add_paper(self, title: str, authors: List[str], url: str, 
                  year: Optional[int] = None, abstract: str = "",
                  relevance_score: float = 0.0):
        """Add a new paper to the database."""
        data = self._load_data()
        
        paper = {
            "title": title,
            "authors": authors,
            "url": url,
            "year": year,
            "abstract": abstract,
            "relevance_score": relevance_score,
            "added_date": datetime.now().isoformat(),
        }
        
        data["papers"].append(paper)
        self._save_data(data)
    
    def get_new_papers_from_list(self, papers: List[Dict]) -> List[Dict]:
        """Filter a list of papers to only include new ones."""
        return [p for p in papers if self.is_new_paper(p.get("title", ""))]
    
    def update_last_review_date(self):
        """Update the last review timestamp."""
        data = self._load_data()
        data["last_review"] = datetime.now().isoformat()
        self._save_data(data)
    
    def get_last_review_date(self) -> Optional[str]:
        """Get the last review timestamp."""
        data = self._load_data()
        return data.get("last_review")
    
    def get_all_papers(self) -> List[Dict]:
        """Get all papers from the database."""
        data = self._load_data()
        return data["papers"]
    
    def get_recent_papers(self, days: int = 30) -> List[Dict]:
        """Get papers added in the last N days."""
        from datetime import timedelta
        
        data = self._load_data()
        cutoff_date = datetime.now() - timedelta(days=days)
        
        recent = []
        for paper in data["papers"]:
            added_date = datetime.fromisoformat(paper["added_date"])
            if added_date >= cutoff_date:
                recent.append(paper)
        
        return recent

    def get_papers_since(self, from_date: str) -> List[Dict]:
        """Get papers with added_date >= from_date.

        Args:
            from_date: ISO date/time string, e.g. "2026-03-01" or "2026-03-01T12:00:00"
        """
        data = self._load_data()
        try:
            cutoff = datetime.fromisoformat(from_date)
        except ValueError as e:
            raise ValueError(
                "Invalid date format. Use YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS"
            ) from e

        papers = []
        for paper in data["papers"]:
            added_raw = paper.get("added_date")
            if not added_raw:
                continue
            try:
                added_date = datetime.fromisoformat(added_raw)
            except ValueError:
                continue
            if added_date >= cutoff:
                papers.append(paper)

        papers.sort(key=lambda p: p.get("added_date", ""))
        return papers

    def replace_all_papers(self, papers: List[Dict]):
        """Replace the full papers collection while preserving last_review."""
        data = self._load_data()
        data["papers"] = papers
        self._save_data(data)
