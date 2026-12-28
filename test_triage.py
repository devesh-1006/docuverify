import tempfile
import unittest
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from triage import analyze, inspect_pdf


class TriageTest(unittest.TestCase):
    def test_review(self):
        self.assertEqual(analyze("hello")["type"], "unknown")
        self.assertIn("Multiple document IDs found", analyze("Invoice No: A\nInvoice No: B")["review"])
        self.assertEqual(analyze("Semester transcript credits GPA")["type"], "transcript")

    def test_pdf(self):
        with tempfile.TemporaryDirectory() as folder:
            for kind, heading in [("certificate", "Certificate of Completion"),
                                  ("invoice", "Invoice Total Amount Due")]:
                path = Path(folder) / "sample.pdf"
                pdf = Canvas(str(path))
                pdf.setFont("Helvetica", 22)
                pdf.drawString(60, 700, heading)
                pdf.drawString(60, 650, "Document ID: ABC123")
                pdf.drawString(60, 600, "2026-12-28")
                pdf.save()
                result = inspect_pdf(path)
                self.assertEqual(result["type"], kind)
                self.assertEqual(result["ids"], ["ABC123"])
                self.assertEqual(result["date_candidates"], ["2026-12-28"])
