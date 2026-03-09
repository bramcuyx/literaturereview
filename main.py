#!/usr/bin/env python3
"""
Main script to run the automated literature review.
Can be run manually or scheduled with cron.
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from review import LiteratureReviewer
from pdf_generator import ReportGenerator


def main():
    print("=" * 70)
    print("AUTOMATED LITERATURE REVIEW SYSTEM")
    print("=" * 70)
    
    try:
        # Run the literature review
        reviewer = LiteratureReviewer()
        papers = reviewer.run_review()
        
        # Generate PDF report if papers were found
        if papers:
            generator = ReportGenerator()
            pdf_path = generator.generate_report(papers)
            
            print("\n" + "=" * 70)
            print("REVIEW COMPLETE")
            print("=" * 70)
            print(f"✓ Found {len(papers)} relevant papers")
            print(f"✓ Report saved to: {pdf_path}")
            print("=" * 70)
        else:
            print("\n" + "=" * 70)
            print("REVIEW COMPLETE - No new papers found")
            print("=" * 70)
        
        return 0
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
