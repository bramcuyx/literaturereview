"""
Literature Review Module
Searches Google Scholar and uses Claude AI to analyze and rank papers.
"""

import os
import time
import json
from typing import List, Dict, Optional
from datetime import datetime
import yaml

from anthropic import Anthropic
from scholarly import scholarly
from dotenv import load_dotenv

from database import PaperDatabase


class LiteratureReviewer:
    def __init__(self, config_path: str = "config.yaml"):
        load_dotenv()
        
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Initialize Claude client
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
        
        self.client = Anthropic(api_key=api_key)
        self.db = PaperDatabase()
        self.resume_state_path = "data/review_state.json"

    def _review_signature(self) -> Dict:
        """Return a small config signature used to validate resume state."""
        return {
            "topic": self.config["research_context"].get("topic"),
            "keywords": self.config["research_context"].get("keywords", []),
            "year_start": self.config["search"].get("year_start"),
            "max_results_per_keyword": self.config["search"].get("max_results_per_keyword"),
        }

    def _paper_key(self, paper: Dict) -> str:
        """Create a stable key for a paper to support resume logic."""
        return (paper.get("title", "").strip().lower(), str(paper.get("year", "")))

    def _load_resume_state(self) -> Optional[Dict]:
        """Load a previous unfinished review state if available and compatible."""
        if not os.path.exists(self.resume_state_path):
            return None

        try:
            with open(self.resume_state_path, "r", encoding="utf-8") as f:
                state = json.load(f)

            if state.get("signature") != self._review_signature():
                print("Found resume state, but config changed. Starting a fresh review.")
                return None

            return state
        except Exception as e:
            print(f"Could not load resume state ({e}). Starting fresh.")
            return None

    def _save_resume_state(self, state: Dict):
        """Persist current review state to disk."""
        os.makedirs(os.path.dirname(self.resume_state_path), exist_ok=True)
        with open(self.resume_state_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)

    def _clear_resume_state(self):
        """Delete resume state after successful completion."""
        if os.path.exists(self.resume_state_path):
            os.remove(self.resume_state_path)
        
    def search_google_scholar(self, keyword: str, max_results: int = 10, 
                             year_start: Optional[int] = None) -> List[Dict]:
        """Search Google Scholar for papers matching the keyword."""
        papers = []
        
        print(f"Searching Google Scholar for: {keyword}")
        
        try:
            # Construct search query with year filter if specified
            query = keyword
            if year_start:
                query = f"{keyword} after:{year_start}"
            
            search_query = scholarly.search_pubs(query)
            
            for i, result in enumerate(search_query):
                if i >= max_results:
                    break
                
                try:
                    # Extract paper information
                    paper = {
                        "title": result.get('bib', {}).get('title', 'Unknown'),
                        "authors": result.get('bib', {}).get('author', []),
                        "year": result.get('bib', {}).get('pub_year'),
                        "abstract": result.get('bib', {}).get('abstract', ''),
                        "url": result.get('pub_url', result.get('eprint_url', '')),
                        "citations": result.get('num_citations', 0),
                        "keyword": keyword,
                    }
                    
                    papers.append(paper)
                    print(f"  Found: {paper['title'][:60]}...")
                    
                    # Be respectful to Google Scholar
                    time.sleep(2)
                    
                except Exception as e:
                    print(f"  Error processing result: {e}")
                    continue
                    
        except Exception as e:
            print(f"Error searching Google Scholar: {e}")
        
        return papers
    
    def analyze_paper_with_claude(self, paper: Dict, research_context: str) -> Dict:
        """Use Claude to analyze a paper's relevance and generate insights."""
        
        paper_text = f"""
Title: {paper['title']}
Authors: {', '.join(paper['authors']) if isinstance(paper['authors'], list) else paper['authors']}
Year: {paper.get('year', 'Unknown')}
Abstract: {paper.get('abstract', 'No abstract available')}
Citations: {paper.get('citations', 0)}
"""
        
        prompt = f"""You are a research assistant helping with a literature review.

Research Context:
{research_context}

Paper to Analyze:
{paper_text}

Please analyze this paper and provide:
1. A relevance score (0.0 to 1.0) indicating how relevant this paper is to the research context
2. A brief summary (2-3 sentences) of why this paper is or isn't relevant
3. Key findings or contributions (if relevant)
4. Any notable connections to the research context

Format your response as:
RELEVANCE_SCORE: [score]
SUMMARY: [summary]
KEY_FINDINGS: [findings]
"""

        try:
            message = self.client.messages.create(
                model=self.config['claude']['model'],
                max_tokens=self.config['claude']['max_tokens'],
                temperature=self.config['claude']['temperature'],
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            response_text = message.content[0].text
            
            # Parse response
            analysis = {
                "relevance_score": 0.5,  # Default
                "summary": "",
                "key_findings": "",
                "raw_analysis": response_text
            }
            
            # Extract relevance score
            for line in response_text.split('\n'):
                if line.startswith('RELEVANCE_SCORE:'):
                    try:
                        score_str = line.split(':', 1)[1].strip()
                        analysis["relevance_score"] = float(score_str)
                    except:
                        pass
                elif line.startswith('SUMMARY:'):
                    analysis["summary"] = line.split(':', 1)[1].strip()
                elif line.startswith('KEY_FINDINGS:'):
                    analysis["key_findings"] = line.split(':', 1)[1].strip()
            
            return analysis
            
        except Exception as e:
            print(f"Error analyzing paper with Claude: {e}")
            return {
                "relevance_score": 0.0,
                "summary": "Error analyzing paper",
                "key_findings": "",
                "raw_analysis": str(e),
                "error": str(e)
            }
    
    def run_review(self) -> List[Dict]:
        """Run the complete literature review process."""
        print(f"\n{'='*60}")
        print(f"Starting Literature Review - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print(f"{'='*60}\n")
        
        research_context = self.config['research_context']
        keywords = research_context['keywords']
        threshold = self.config['analysis']['relevance_threshold']

        # Try to resume from a previous interrupted run
        state = self._load_resume_state()
        if state and state.get("stage") in {"search_complete", "analysis_in_progress"}:
            print("Resuming from saved intermediate results...")
            all_papers = state.get("all_papers", [])
            new_papers = state.get("new_papers", [])
            analyzed_lookup = state.get("analyzed_lookup", {})
        else:
            # Collect all papers from all keywords
            all_papers = []
            for keyword in keywords:
                papers = self.search_google_scholar(
                    keyword=keyword,
                    max_results=self.config['search']['max_results_per_keyword'],
                    year_start=self.config['search'].get('year_start')
                )
                all_papers.extend(papers)

            print(f"\nFound {len(all_papers)} total papers")

            # Filter for new papers only
            new_papers = self.db.get_new_papers_from_list(all_papers)
            analyzed_lookup = {}

            state = {
                "created_at": datetime.now().isoformat(),
                "signature": self._review_signature(),
                "stage": "search_complete",
                "all_papers": all_papers,
                "new_papers": new_papers,
                "analyzed_lookup": analyzed_lookup,
            }
            self._save_resume_state(state)
        
        print(f"Identified {len(new_papers)} new papers\n")
        
        if not new_papers:
            print("No new papers found.")
            return []
        
        # Analyze each new paper with Claude
        analyzed_papers = []
        context_text = f"{research_context['topic']}\n{research_context['description']}"
        state["stage"] = "analysis_in_progress"
        self._save_resume_state(state)

        # Rebuild in-memory relevant list from already analyzed checkpointed papers
        for cached in analyzed_lookup.values():
            if cached.get('relevance_score', 0) >= threshold:
                analyzed_papers.append(cached)
        
        for i, paper in enumerate(new_papers, 1):
            paper_key = "||".join(self._paper_key(paper))

            if paper_key in analyzed_lookup:
                print(f"Skipping already analyzed paper {i}/{len(new_papers)}: {paper['title'][:50]}...")
                continue

            print(f"Analyzing paper {i}/{len(new_papers)}: {paper['title'][:50]}...")
            
            analysis = self.analyze_paper_with_claude(paper, context_text)
            if analysis.get("error"):
                state["last_error"] = analysis["error"]
                self._save_resume_state(state)
                print("Stopping run due to analysis error. You can rerun and resume from this point.")
                break

            paper['analysis'] = analysis
            paper['relevance_score'] = analysis['relevance_score']
            analyzed_lookup[paper_key] = paper
            state["analyzed_lookup"] = analyzed_lookup
            self._save_resume_state(state)
            
            # Only include papers above relevance threshold
            if paper['relevance_score'] >= threshold:
                analyzed_papers.append(paper)
                
                # Add to database
                if self.db.is_new_paper(paper['title']):
                    self.db.add_paper(
                        title=paper['title'],
                        authors=paper['authors'] if isinstance(paper['authors'], list) else [paper['authors']],
                        url=paper['url'],
                        year=paper.get('year'),
                        abstract=paper.get('abstract', ''),
                        relevance_score=paper['relevance_score']
                    )
            
            time.sleep(1)  # Rate limiting
        
        # Sort by relevance score
        analyzed_papers.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        # Limit to max papers in report
        max_papers = self.config['output']['max_papers_in_report']
        analyzed_papers = analyzed_papers[:max_papers]
        
        print(f"\n{len(analyzed_papers)} relevant papers will be included in the report\n")
        
        # Update last review date
        self.db.update_last_review_date()
        state["stage"] = "complete"
        self._clear_resume_state()
        
        return analyzed_papers


if __name__ == "__main__":
    reviewer = LiteratureReviewer()
    papers = reviewer.run_review()
    
    print(f"\nReview complete! Found {len(papers)} relevant papers.")
