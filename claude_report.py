"""
Claude-powered report generator.
Uses Claude to create comprehensive, well-structured literature reviews.
"""

import os
from typing import List, Dict
from datetime import datetime
from anthropic import Anthropic
from dotenv import load_dotenv


class ClaudeReportGenerator:
    """Use Claude to generate comprehensive literature review reports."""
    
    def __init__(self):
        load_dotenv()
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    def generate_report(self, papers: List[Dict], research_context: Dict, 
                       output_path: str, title_prefix: str = "") -> str:
        """
        Use Claude to generate a comprehensive literature review report.
        
        Args:
            papers: List of paper dictionaries
            research_context: Research topic and description
            output_path: Path to save the report
            title_prefix: Optional prefix for the report title
        """
        
        # Prepare papers data for Claude
        papers_json = []
        for i, paper in enumerate(papers, 1):
            papers_json.append({
                "number": i,
                "title": paper.get("title", ""),
                "authors": paper.get("authors", []),
                "year": paper.get("year", ""),
                "abstract": paper.get("abstract", ""),
                "url": paper.get("url", ""),
                "doi": paper.get("doi", ""),
                "citations": paper.get("citations", 0),
                "relevance_score": paper.get("relevance_score", 0),
                "source": paper.get("source", "")
            })
        
        prompt = f"""You are an expert academic writer creating a literature review report.

# Research Context
Topic: {research_context.get('topic', '')}
Description: {research_context.get('description', '')}
Keywords: {', '.join(research_context.get('keywords', []))}

# Papers to Review
{len(papers)} papers found

Papers data:
```json
{papers_json}
```

# Your Task
Create a comprehensive, well-structured Markdown literature review report with the following sections:

1. **Title**: "{title_prefix}Literature Review" with generation date
2. **Research Context**: Topic, description, and keywords
3. **Executive Summary**: Brief overview highlighting key findings and themes across papers
4. **Thematic Analysis**: Group papers by themes/topics and discuss connections
5. **Individual Papers**: For each paper:
   - Title (as heading)
   - Authors, year, citations, relevance score
   - Link to paper
   - Full abstract
   - Key contributions and relevance to the research topic
6. **Research Gaps**: Identify gaps in current literature
7. **Future Directions**: Suggest areas for further research

Requirements:
- Use proper Markdown formatting
- Be comprehensive but concise
- Highlight connections between papers
- Focus on relevance to the research topic
- Include all paper abstracts in full
- Make it publication-ready

Generate the complete report now."""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=16000,
                temperature=0.3,
                messages=[{"role": "user", "content": prompt}]
            )
            
            report_content = response.content[0].text
            
            # Save report
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            print(f"✓ Claude generated comprehensive report: {output_path}")
            return output_path
            
        except Exception as e:
            print(f"Error generating Claude report: {e}")
            # Fallback to simple report
            return self._generate_simple_report(papers, research_context, output_path, title_prefix)
    
    def _generate_simple_report(self, papers: List[Dict], research_context: Dict, 
                                output_path: str, title_prefix: str) -> str:
        """Fallback: Generate simple report without Claude."""
        
        from markdown_generator import ReportGenerator
        gen = ReportGenerator(research_context)
        return gen.generate_report(papers, output_path, title_prefix)
