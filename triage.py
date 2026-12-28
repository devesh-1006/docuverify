"""Local first-page triage for DocuVerify demo PDFs."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

EXAMPLES = {
    "certificate": [
        "certificate of completion awarded to student",
        "certificate of achievement presented to recipient",
        "this certifies that successfully completed the course",
        "certificate of participation issued by university",
    ],
    "invoice": [
        "invoice number total amount due",
        "tax invoice bill to subtotal",
        "invoice payment terms unit price quantity",
        "balance due invoice date customer",
    ],
    "transcript": [
        "academic transcript grade point average",
        "transcript course credits grade semester",
        "student marks statement semester results",
        "official transcript cumulative gpa credits",
    ],
}
samples = [(text, label) for label, texts in EXAMPLES.items() for text in texts]
model = make_pipeline(TfidfVectorizer(stop_words="english"), LogisticRegression(C=4))
model.fit(*zip(*samples))


def analyze(text):
    probabilities = model.predict_proba([text])[0]
    label = str(model.classes_[probabilities.argmax()])
    flags = []
    if probabilities.max() < 0.55:
        label = "unknown"
        flags.append("Insufficient evidence for document type")
    ids = re.findall(r"(?im)^\s*(?:certificate|invoice|document)[ \t]+(?:id|no\.?|number)[ :#\t]+([\w/-]+(?:[ \t]+\d+)*)(?=[ \t]*$)", text)
    ids = ["".join(value.split()) for value in ids]
    if not ids:
        flags.append("No labeled document ID found")
    elif len(set(ids)) > 1:
        flags.append("Multiple document IDs found")
    normalized = re.sub(r"(?<=\d)[ \t]+(?=\d)", "", text)
    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", normalized)
    return {"type": label, "ids": ids, "date_candidates": dates, "review": flags}


def inspect_pdf(path):
    with tempfile.TemporaryDirectory() as folder:
        prefix = Path(folder) / "page"
        subprocess.run(["pdftoppm", "-singlefile", "-scale-to", "2200", "-png",
                        str(Path(path).resolve()), str(prefix)], check=True, timeout=30)
        text = subprocess.check_output(["tesseract", str(prefix) + ".png", "stdout",
                                        "-l", "eng", "--psm", "6"], text=True, timeout=45)
    return analyze(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf")
    print(json.dumps(inspect_pdf(parser.parse_args().pdf), indent=2))
