"""
Main entry point for Claude-powered literature review system.
"""

import argparse
from datetime import datetime
from claude_search import ClaudeSearch
from claude_report import ClaudeReportGenerator
from database import PaperDatabase
import yaml


def main():
    parser = argparse.ArgumentParser(description="Claude-powered literature review")
    parser.add_argument("--from-date", type=str, 
                       help="Date filter (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)")
    args = parser.parse_args()
    
    # Load config
    with open("config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    print("=" * 70)
    print("CLAUDE-POWERED LITERATURE REVIEW SYSTEM")
    print("=" * 70)
    
    # Initialize
    searcher = ClaudeSearch()
    report_gen = ClaudeReportGenerator()
    db = PaperDatabase()
    
    # Handle report recreation
    if args.from_date:
        papers = db.get_papers_since(args.from_date)
        if papers:
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
            output_path = f"reports/literature_review_since_{args.from_date}_{timestamp}.md"
            report_gen.generate_report(
                papers, 
                config["research_context"],
                output_path,
                title_prefix=f"(since {args.from_date}) "
            )
            print(f"\n✓ Report generated: {output_path}")
        else:
            print(f"No papers found since {args.from_date}")
        return
    
    # Run new search
    print("\n" + "=" * 60)
    print(f"Starting Literature Review - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60 + "\n")
    
    topic = config["research_context"]["topic"]
    keywords = config["research_context"]["keywords"]
    max_per_keyword = config["search"]["max_results_per_keyword"]
    
    all_papers = []
    
    print(f"Searching for papers on: {topic}")
    print(f"Keywords: {', '.join(keywords)}\n")
    
    # Search using Claude
    for keyword in keywords:
        print(f"Searching keyword: {keyword}")
        papers = searcher.search_papers(topic, [keyword], max_papers=max_per_keyword)
        print(f"  Found {len(papers)} papers")
        all_papers.extend(papers)
    
    # Deduplicate and save
    new_papers = []
    for paper in all_papers:
        if db.is_new_paper(paper["title"], paper.get("authors", [])):
            db.add_paper(
                title=paper["title"],
                authors=paper.get("authors", []),
                url=paper.get("url", ""),
                year=paper.get("year"),
                abstract=paper.get("abstract", ""),
                relevance_score=paper.get("relevance_score", 0.0)
            )
            # Add metadata for report
            paper["added_date"] = datetime.now().isoformat()
            new_papers.append(paper)
    
    print(f"\n✓ Found {len(all_papers)} total papers")
    print(f"✓ Added {len(new_papers)} new papers to database")
    
    if new_papers:
        # Generate report
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
        output_path = f"reports/literature_review_{timestamp}.md"
        
        report_gen.generate_report(
            new_papers,
            config["research_context"],
            output_path
        )
        
        print(f"\n{'=' * 70}")
        print("REVIEW COMPLETE")
        print(f"{'=' * 70}")
        print(f"✓ New papers: {len(new_papers)}")
        print(f"✓ Report: {output_path}")
    else:
        print("\nNo new papers found.")


if __name__ == "__main__":
    main()
