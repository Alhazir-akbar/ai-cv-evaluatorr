"""
PDF parsing utilities for extracting text from PDF files.
"""
import os
from typing import Optional, Dict, Any
import PyPDF2
import pdfplumber
from fastapi import HTTPException


class PDFParser:
    """PDF parsing utility class."""
    
    @staticmethod
    def extract_text(file_path: str, method: str = "pdfplumber") -> Dict[str, Any]:
        """
        Extract text from PDF file.
        
        Args:
            file_path: Path to PDF file
            method: Parsing method ("pypdf2" or "pdfplumber")
            
        Returns:
            Dict containing:
                - text_content: Extracted text
                - page_count: Number of pages
                - metadata: PDF metadata
                
        Raises:
            HTTPException: If parsing fails
        """
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
        
        if method == "pdfplumber":
            return PDFParser._extract_with_pdfplumber(file_path)
        elif method == "pypdf2":
            return PDFParser._extract_with_pypdf2(file_path)
        else:
            raise ValueError(f"Unknown parsing method: {method}")
    
    @staticmethod
    def _extract_with_pdfplumber(file_path: str) -> Dict[str, Any]:
        """
        Extract text using pdfplumber (better for complex PDFs).
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dict with extracted data
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                text_content = ""
                page_count = len(pdf.pages)
                
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + "\n\n"
                
                # Get metadata
                metadata = pdf.metadata or {}
                
                return {
                    "text_content": text_content.strip(),
                    "page_count": page_count,
                    "metadata": {
                        "title": metadata.get("Title", ""),
                        "author": metadata.get("Author", ""),
                        "creator": metadata.get("Creator", ""),
                        "producer": metadata.get("Producer", ""),
                    }
                }
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to parse PDF with pdfplumber: {str(e)}"
            )
    
    @staticmethod
    def _extract_with_pypdf2(file_path: str) -> Dict[str, Any]:
        """
        Extract text using PyPDF2 (fallback method).
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dict with extracted data
        """
        try:
            with open(file_path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text_content = ""
                page_count = len(pdf_reader.pages)
                
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_content += page_text + "\n\n"
                
                # Get metadata
                metadata = pdf_reader.metadata or {}
                
                return {
                    "text_content": text_content.strip(),
                    "page_count": page_count,
                    "metadata": {
                        "title": getattr(metadata, "title", ""),
                        "author": getattr(metadata, "author", ""),
                        "creator": getattr(metadata, "creator", ""),
                        "producer": getattr(metadata, "producer", ""),
                    }
                }
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to parse PDF with PyPDF2: {str(e)}"
            )
    
    @staticmethod
    def validate_pdf(file_path: str) -> bool:
        """
        Validate that file is a valid PDF.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            bool: True if valid PDF
        """
        try:
            with open(file_path, "rb") as file:
                # Check PDF header
                header = file.read(5)
                return header == b'%PDF-'
        except Exception:
            return False
