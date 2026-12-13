"""Sheet Scan: pull text, linework, symbols, scale and stated quantities out of construction drawing PDFs.

Vector first. Falls back to OCR on a rendered image, then to image tiles for a person (or Claude) to read.
Every number carries the method it came from and a confidence flag.
"""
__version__ = "0.1.0"
