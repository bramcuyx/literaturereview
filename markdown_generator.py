"""
Markdown Report Generator
Creates markdown reports from literature review findings.
"""

from datetime import datetime
from typing import List, Dict
import os


class ReportGenerator:
    def __init__(self, config_path: str = "config.yaml"):
        import yaml
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)

    def _paper_block(self, paper: Dict, index: int) -> str:
        authors = paper.get("authors", [])
        if isinstance(authors, list):
            authors_str = ", ".join(authors) if authors else "N/A"
        else:
            authors_str = str(authors)

        year = paper.get("year", "N/A")
        citations = paper.get("citations", 0)
        relevance = paper.get("relevance_score", 0)
        url = paper.get("url", "")
        abstract = paper.get("abstract", "")
        analysis = paper.get("analysis", {})

        lines = [
            f"## {index}. {paper.get('title', 'Untitled')}",
            "",
            f"- **Authors:** {authors_str}",
            f"- **Year:** {year}",
            f"- **Citations:** {citations}",
            f"- **Relevance Score:** {relevance:.2f}" if isinstance(relevance, (int, float)) else f"- **Relevance Score:** {relevance}",
        ]

        if url:
            lines.append(f"- **Link:** {url}")

        added_date = paper.get("added_date")
        if added_date:
            lines.append(f"- **Added Date:** {added_date}")

        if abstract:
            lines.extend(["", "### Abstract", "", abstract])

        if analysis:
            summary = analysis.get("summary")
            findings = analysis.get("key_findings")
            if summary:
                lines.extend(["", "### Relevance Summary", "", summary])
            if findings:
                lines.extend(["", "### Key Findings", "", findings])

        lines.extend(["", "---", ""])
        return "\n".join(lines)

    def generate_report(self, papers: List[Dict], output_filename: str = None, title_prefix: str = "Literature Review") -> str:
        """Generate markdown report from papers."""
        if not papers:
            print("No papers to include in report")
            return None

        output_dir = self.config["output"]["report_directory"]
        os.makedirs(output_dir, exist_ok=True)

        if not output_filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"literature_review_{timestamp}.md"

        output_path = os.path.join(output_dir, output_filename)
        context = self.config["research_context"]

        lines = [
            f"# {title_prefix}",
            "",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Research Context",
            "",
            f"**Topic:** {context.get('topic', 'N/A')}",
            "",
            "### Description",
            "",
            context.get("description", "").strip(),
            "",
            "### Keywords",
            "",
            ", ".join(context.get("keywords", [])),
            "",
            "## Executive Summary",
            "",
            f"This report contains {len(papers)} papers.",
            "",
            "## Papers",
            "",
        ]

        for i, paper in enumerate(papers, 1):
            lines.append(self._paper_block(paper, i))

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines).strip() + "\n")

        print(f"Report saved to: {output_path}")
        return output_path
