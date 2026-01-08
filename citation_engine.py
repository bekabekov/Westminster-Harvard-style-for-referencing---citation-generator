"""
Westminster Harvard Citation Generator Engine
Competes with Gemini - Built by Claude
"""

import re
import pdfplumber
from pypdf import PdfReader
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional, List
import json


@dataclass
class SourceMetadata:
    """Holds extracted metadata from a document"""
    source_type: str = "book"  # book, journal, webpage, report, etc.
    authors: List[str] = field(default_factory=list)
    year: Optional[str] = None
    title: Optional[str] = None
    subtitle: Optional[str] = None
    edition: Optional[str] = None
    publisher: Optional[str] = None
    place: Optional[str] = None
    journal_name: Optional[str] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None
    total_pages: int = 0
    doi: Optional[str] = None
    url: Optional[str] = None
    accessed_date: Optional[str] = None
    isbn: Optional[str] = None
    editor: Optional[str] = None
    organization: Optional[str] = None


class CitationEngine:
    """Main engine for extracting metadata and generating citations"""
    
    def __init__(self):
        self.metadata = SourceMetadata()
        self.raw_text = ""
        self.first_pages_text = ""
    
    def extract_from_pdf(self, pdf_path: str) -> SourceMetadata:
        """Extract all possible metadata from a PDF"""
        
        # Get basic metadata from pypdf
        try:
            reader = PdfReader(pdf_path)
            meta = reader.metadata
            self.metadata.total_pages = len(reader.pages)
            
            if meta:
                if meta.title:
                    self.metadata.title = self._clean_text(meta.title)
                if meta.author:
                    self.metadata.authors = self._parse_authors(meta.author)
        except Exception as e:
            print(f"pypdf error: {e}")
        
        # Extract text for intelligent parsing
        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Get first 3 pages for metadata extraction
                for i, page in enumerate(pdf.pages[:3]):
                    text = page.extract_text()
                    if text:
                        self.first_pages_text += text + "\n"
                
                # Get all text
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        self.raw_text += text + "\n"
        except Exception as e:
            print(f"pdfplumber error: {e}")
        
        # Intelligent extraction from text
        self._extract_from_text()
        
        return self.metadata
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        if not text:
            return ""
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def _parse_authors(self, author_string: str) -> List[str]:
        """Parse author string into list of authors"""
        if not author_string:
            return []
        
        # Split by common delimiters
        authors = re.split(r'[,;&]|\band\b', author_string)
        return [a.strip() for a in authors if a.strip()]
    
    def _extract_from_text(self):
        """Extract metadata from document text using patterns"""
        text = self.first_pages_text
        full_text = self.raw_text
        
        # Extract DOI
        doi_match = re.search(r'(?:doi[:\s]*)?10\.\d{4,}/[^\s]+', text, re.IGNORECASE)
        if doi_match:
            self.metadata.doi = doi_match.group().strip()
            self.metadata.source_type = "journal"
        
        # Extract ISBN
        isbn_match = re.search(r'ISBN[:\s-]*([0-9X-]{10,17})', text, re.IGNORECASE)
        if isbn_match:
            self.metadata.isbn = isbn_match.group(1)
            self.metadata.source_type = "book"
        
        # Extract year - look for patterns like "Updated June 2016", copyright, etc.
        year_patterns = [
            r'Updated\s+\w+\s+(\d{4})',
            r'©\s*(\d{4})',
            r'Copyright\s*(?:\(c\))?\s*(\d{4})',
            r'Published\s+(\d{4})',
            r'\b(20[0-2]\d)\b',
            r'\b(19\d{2})\b',
        ]
        for pattern in year_patterns:
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match and not self.metadata.year:
                year = match.group(1)
                if 1900 <= int(year) <= datetime.now().year:
                    self.metadata.year = year
                    break
        
        # Extract URL - prioritize institutional URLs (ac.uk, edu, gov)
        # First look for institutional URLs
        inst_url_match = re.search(r'(https?://[^\s<>"]*(?:\.ac\.uk|\.edu|\.gov)[^\s<>"]*)', full_text)
        if inst_url_match:
            self.metadata.url = inst_url_match.group(1).rstrip('.')
        else:
            # Look for any URL that appears in footer/header areas (last pages)
            last_page_text = self.raw_text[-2000:] if len(self.raw_text) > 2000 else self.raw_text
            url_match = re.search(r'(https?://[^\s<>"]+|www\.[^\s<>"]+)', last_page_text)
            if url_match:
                url = url_match.group(1)
                if not url.startswith('http'):
                    url = 'https://' + url
                # Avoid example URLs from content
                if 'guardian' not in url and 'youtube' not in url.lower() and 'example' not in url:
                    self.metadata.url = url.rstrip('.')
        
        # Extract title from first page - usually the largest/first text
        lines = text.split('\n')
        for line in lines[:10]:
            line = line.strip()
            # Skip very short lines or common headers
            if len(line) > 10 and not line.lower().startswith('page') and not self.metadata.title:
                # Clean up the title
                if ':' in line and len(line.split(':')[0]) > 5:
                    self.metadata.title = self._clean_text(line)
                    break
                elif len(line) > 15:
                    self.metadata.title = self._clean_text(line)
                    break
        
        # Extract organization/publisher from patterns
        org_patterns = [
            r'UNIVERSITY\s+OF\s+(\w+(?:\s+\w+)*)',
            r'(University\s+of\s+\w+(?:\s+\w+)*)',
            r'Published\s+by\s+([A-Z][^\n.]+)',
            r'Publisher[:\s]+([A-Z][^\n.]+)',
        ]
        for pattern in org_patterns:
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match:
                org = self._clean_text(match.group(1) if '(' in pattern else match.group(0))
                if 'westminster' in org.lower():
                    self.metadata.organization = "University of Westminster"
                    self.metadata.publisher = "University of Westminster"
                else:
                    self.metadata.organization = org
                    self.metadata.publisher = org
                break
        
        # Extract volume/issue for journals
        vol_match = re.search(r'Vol(?:ume)?\.?\s*(\d+)', text, re.IGNORECASE)
        if vol_match:
            self.metadata.volume = vol_match.group(1)
            self.metadata.source_type = "journal"
        
        issue_match = re.search(r'(?:Issue|No\.?|Number)\s*(\d+)', text, re.IGNORECASE)
        if issue_match:
            self.metadata.issue = issue_match.group(1)
        
        # Detect source type from content
        text_lower = full_text.lower()
        if 'journal' in text_lower and ('article' in text_lower or 'vol' in text_lower):
            self.metadata.source_type = "journal"
        elif 'report' in text_lower and 'findings' in text_lower:
            self.metadata.source_type = "report"
        elif 'conference' in text_lower or 'proceedings' in text_lower:
            self.metadata.source_type = "conference"
        elif 'guide' in text_lower or 'handbook' in text_lower or 'booklet' in text_lower:
            self.metadata.source_type = "book"
        elif 'webpage' in text_lower or '.ac.uk' in text_lower or '.com' in text_lower:
            self.metadata.source_type = "webpage"
        
        # If we found organization but no authors, use org as author
        if not self.metadata.authors and self.metadata.organization:
            self.metadata.authors = []  # Will use organization in formatting
    
    def _format_author_citation(self, authors: List[str]) -> str:
        """Format authors for in-text citation"""
        if not authors:
            # Use organization if available
            if self.metadata.organization:
                return self.metadata.organization
            return "Unknown"
        
        # Get surnames
        surnames = []
        for author in authors:
            parts = author.split()
            if parts:
                # Assume last word is surname
                surnames.append(parts[-1])
        
        if len(surnames) == 1:
            return surnames[0]
        elif len(surnames) == 2:
            return f"{surnames[0]} and {surnames[1]}"
        elif len(surnames) == 3:
            return f"{surnames[0]}, {surnames[1]} and {surnames[2]}"
        else:
            return f"{surnames[0]} et al."
    
    def _format_author_reference(self, authors: List[str]) -> str:
        """Format authors for reference list (Surname, Initials.)"""
        if not authors:
            return "Unknown"
        
        formatted = []
        for author in authors:
            parts = author.split()
            if len(parts) >= 2:
                surname = parts[-1]
                initials = '.'.join([p[0].upper() for p in parts[:-1]]) + '.'
                formatted.append(f"{surname}, {initials}")
            elif parts:
                formatted.append(parts[0])
        
        if len(formatted) == 1:
            return formatted[0]
        elif len(formatted) == 2:
            return f"{formatted[0]} and {formatted[1]}"
        elif len(formatted) == 3:
            return f"{formatted[0]}, {formatted[1]} and {formatted[2]}"
        else:
            return f"{formatted[0]} et al."
    
    def generate_in_text_citation(self, page_number: Optional[int] = None) -> dict:
        """Generate in-text citation options"""
        author_text = self._format_author_citation(self.metadata.authors)
        year = self.metadata.year or "no date"
        
        result = {
            "standard": f"({author_text}, {year})",
            "author_in_sentence": f"{author_text} ({year})",
        }
        
        if page_number:
            result["direct_quote"] = f"({author_text}, {year}, p{page_number})"
            result["direct_quote_author_in_sentence"] = f"{author_text} ({year}, p{page_number})"
        
        return result
    
    def generate_full_reference(self) -> str:
        """Generate full Westminster Harvard reference"""
        m = self.metadata
        
        # Format author
        author = self._format_author_reference(m.authors) if m.authors else (m.organization or "Unknown")
        
        # Format year
        year = f"({m.year})" if m.year else "(no date)"
        
        # Format title
        title = m.title or "Untitled"
        if m.subtitle:
            title = f"{title}: {m.subtitle}"
        
        # Build reference based on source type
        if m.source_type == "book":
            ref = f"{author} {year}. {title}"
            if m.edition and m.edition != "1":
                ref += f", {m.edition} ed."
            ref += "."
            if m.place:
                ref += f" {m.place}:"
            if m.publisher:
                ref += f" {m.publisher}."
            if m.url:
                ref += f" Available from {m.url}"
                if m.accessed_date:
                    ref += f" [Accessed {m.accessed_date}]."
                else:
                    ref += f" [Accessed {datetime.now().strftime('%d %B %Y')}]."
        
        elif m.source_type == "journal":
            ref = f"{author} {year}. {title}."
            if m.journal_name:
                ref += f" {m.journal_name},"
            if m.volume:
                ref += f" {m.volume}"
            if m.issue:
                ref += f" ({m.issue})"
            if m.pages:
                ref += f", {m.pages}"
            ref += "."
            if m.doi:
                ref += f" Available from http://dx.doi.org/{m.doi}"
                ref += f" [Accessed {datetime.now().strftime('%d %B %Y')}]."
            elif m.url:
                ref += f" Available from {m.url}"
                ref += f" [Accessed {datetime.now().strftime('%d %B %Y')}]."
        
        elif m.source_type == "webpage":
            ref = f"{author} {year}. {title}."
            if m.organization:
                ref += f" {m.organization}."
            if m.url:
                ref += f" Available from {m.url}"
                ref += f" [Accessed {datetime.now().strftime('%d %B %Y')}]."
        
        elif m.source_type == "report":
            ref = f"{author} {year}. {title}."
            if m.place:
                ref += f" {m.place}:"
            if m.publisher:
                ref += f" {m.publisher}."
            if m.url:
                ref += f" Available from {m.url}"
                ref += f" [Accessed {datetime.now().strftime('%d %B %Y')}]."
        
        else:
            # Default format
            ref = f"{author} {year}. {title}."
            if m.publisher:
                ref += f" {m.publisher}."
            if m.url:
                ref += f" Available from {m.url}"
                ref += f" [Accessed {datetime.now().strftime('%d %B %Y')}]."
        
        return ref
    
    def generate_all(self, page_number: Optional[int] = None) -> dict:
        """Generate all citation formats"""
        return {
            "metadata": {
                "source_type": self.metadata.source_type,
                "authors": self.metadata.authors,
                "year": self.metadata.year,
                "title": self.metadata.title,
                "publisher": self.metadata.publisher,
                "doi": self.metadata.doi,
                "isbn": self.metadata.isbn,
                "total_pages": self.metadata.total_pages,
                "url": self.metadata.url,
            },
            "in_text_citations": self.generate_in_text_citation(page_number),
            "full_reference": self.generate_full_reference(),
        }
    
    def set_metadata(self, **kwargs):
        """Manually set or override metadata"""
        for key, value in kwargs.items():
            if hasattr(self.metadata, key):
                setattr(self.metadata, key, value)


def process_pdf(pdf_path: str, page_number: Optional[int] = None) -> dict:
    """Main function to process a PDF and return citations"""
    engine = CitationEngine()
    engine.extract_from_pdf(pdf_path)
    return engine.generate_all(page_number)


if __name__ == "__main__":
    # Test with sample PDF
    result = process_pdf("test_document.pdf", page_number=5)
    print(json.dumps(result, indent=2))
