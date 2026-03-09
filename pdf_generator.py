"""
PDF Report Generator
Creates formatted PDF reports from literature review findings.
"""

from datetime import datetime
from typing import List, Dict
from fpdf import FPDF
import os


class PDFReport(FPDF):
    def __init__(self, title: str, research_context: Dict):
        super().__init__()
        self.title_text = title
        self.research_context = research_context
        
    def header(self):
        # Logo/Title
        self.set_font('Arial', 'B', 16)
        self.cell(0, 10, 'Literature Review Report', 0, 1, 'C')
        self.set_font('Arial', '', 10)
        self.cell(0, 5, f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}', 0, 1, 'C')
        self.ln(5)
        
    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}}', 0, 0, 'C')
    
    def chapter_title(self, title: str):
        self.set_font('Arial', 'B', 14)
        self.set_fill_color(200, 220, 255)
        self.cell(0, 10, title, 0, 1, 'L', 1)
        self.ln(4)
    
    def chapter_body(self, body: str):
        self.set_font('Arial', '', 11)
        self.multi_cell(0, 6, body)
        self.ln()
    
    def add_research_context(self):
        self.chapter_title('Research Context')
        
        context = self.research_context
        body = f"Topic: {context['topic']}\n\n"
        body += f"Description:\n{context['description']}\n\n"
        body += f"Keywords: {', '.join(context['keywords'])}"
        
        self.chapter_body(body)
    
    def add_paper(self, paper: Dict, index: int):
        self.set_font('Arial', 'B', 12)
        self.set_text_color(0, 0, 139)
        
        # Paper number and title
        title = f"{index}. {paper['title']}"
        self.multi_cell(0, 6, title)
        
        self.set_text_color(0, 0, 0)
        self.set_font('Arial', '', 10)
        
        # Authors
        authors = paper.get('authors', [])
        if isinstance(authors, list):
            authors_str = ', '.join(authors[:5])  # Limit to first 5 authors
            if len(authors) > 5:
                authors_str += ' et al.'
        else:
            authors_str = str(authors)
        
        self.set_font('Arial', 'I', 10)
        self.multi_cell(0, 5, f"Authors: {authors_str}")
        
        # Year and citations
        self.set_font('Arial', '', 10)
        year = paper.get('year', 'N/A')
        citations = paper.get('citations', 0)
        self.cell(0, 5, f"Year: {year} | Citations: {citations} | Relevance Score: {paper.get('relevance_score', 0):.2f}", 0, 1)
        
        # URL
        if paper.get('url'):
            self.set_text_color(0, 0, 255)
            self.set_font('Arial', 'U', 9)
            self.cell(0, 5, f"Link: {paper['url']}", 0, 1, link=paper['url'])
            self.set_text_color(0, 0, 0)
        
        self.ln(2)
        
        # Abstract
        if paper.get('abstract'):
            self.set_font('Arial', 'B', 10)
            self.cell(0, 5, 'Abstract:', 0, 1)
            self.set_font('Arial', '', 9)
            abstract = paper['abstract'][:500]  # Limit abstract length
            if len(paper['abstract']) > 500:
                abstract += '...'
            self.multi_cell(0, 4, abstract)
            self.ln(2)
        
        # Analysis summary
        if paper.get('analysis'):
            analysis = paper['analysis']
            
            if analysis.get('summary'):
                self.set_font('Arial', 'B', 10)
                self.cell(0, 5, 'Relevance Summary:', 0, 1)
                self.set_font('Arial', '', 9)
                self.multi_cell(0, 4, analysis['summary'])
                self.ln(2)
            
            if analysis.get('key_findings'):
                self.set_font('Arial', 'B', 10)
                self.cell(0, 5, 'Key Findings:', 0, 1)
                self.set_font('Arial', '', 9)
                self.multi_cell(0, 4, analysis['key_findings'])
        
        self.ln(5)
        
        # Add a separator line
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)


class ReportGenerator:
    def __init__(self, config_path: str = "config.yaml"):
        import yaml
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
    
    def generate_report(self, papers: List[Dict], output_filename: str = None) -> str:
        """Generate PDF report from analyzed papers."""
        
        if not papers:
            print("No papers to include in report")
            return None
        
        # Create output directory
        output_dir = self.config['output']['report_directory']
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate filename if not provided
        if not output_filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"literature_review_{timestamp}.pdf"
        
        output_path = os.path.join(output_dir, output_filename)
        
        # Create PDF
        pdf = PDFReport(
            title="Literature Review",
            research_context=self.config['research_context']
        )
        
        pdf.alias_nb_pages()
        pdf.add_page()
        
        # Add research context
        pdf.add_research_context()
        
        # Add executive summary
        pdf.chapter_title('Executive Summary')
        summary = f"This review identified {len(papers)} relevant papers "
        summary += f"for the research topic: {self.config['research_context']['topic']}.\n\n"
        summary += f"Papers are ranked by relevance score (0.0 to 1.0) based on their "
        summary += f"alignment with the research context."
        pdf.chapter_body(summary)
        
        # Add papers section
        pdf.add_page()
        pdf.chapter_title(f'Papers Found ({len(papers)} total)')
        
        for i, paper in enumerate(papers, 1):
            pdf.add_paper(paper, i)
            
            # Add new page if needed
            if i < len(papers) and pdf.get_y() > 250:
                pdf.add_page()
        
        # Save PDF
        pdf.output(output_path)
        print(f"Report saved to: {output_path}")
        
        return output_path


if __name__ == "__main__":
    # Test the report generator
    generator = ReportGenerator()
    
    # Sample data
    test_papers = [{
        "title": "Test Paper",
        "authors": ["Author One", "Author Two"],
        "year": 2024,
        "url": "https://example.com",
        "abstract": "This is a test abstract.",
        "citations": 10,
        "relevance_score": 0.85,
        "analysis": {
            "summary": "Highly relevant test paper",
            "key_findings": "Important findings here"
        }
    }]
    
    generator.generate_report(test_papers, "test_report.pdf")
