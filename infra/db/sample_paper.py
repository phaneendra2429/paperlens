from typing import List


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_minimal_pdf(pages_lines: List[List[str]]) -> bytes:
    """
    Build a valid, multi-page PDF 1.4 binary using pure Python.
    Both PyMuPDF and PDF.js render this cleanly with selectable text.
    """
    objects: List[bytes] = []

    # Object 1: Catalog
    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")

    # Object 2: Pages (placeholder, updated after page objects are created)
    page_obj_nums: List[int] = []
    # Object 3: Font (Helvetica)
    font_obj_num = 3
    next_obj_num = 4

    page_and_content_objs: List[bytes] = []
    for lines in pages_lines:
        content_num = next_obj_num
        page_num = next_obj_num + 1
        next_obj_num += 2
        page_obj_nums.append(page_num)

        stream_cmds = ["BT", "/F1 11 Tf", "54 740 Td", "15 TL"]
        for line in lines:
            stream_cmds.append(f"({_pdf_escape(line)}) Tj T*")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")

        content_obj = (
            f"{content_num} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )
        page_obj = (
            f"{page_num} 0 obj\n"
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_obj_num} 0 R >> >> "
            f"/Contents {content_num} 0 R >>\nendobj\n"
        ).encode("ascii")

        page_and_content_objs.append(content_obj)
        page_and_content_objs.append(page_obj)

    kids = " ".join(f"{n} 0 R" for n in page_obj_nums)
    pages_obj = f"2 0 obj\n<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_nums)} >>\nendobj\n".encode("ascii")
    font_obj = b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"

    all_objs = [objects[0], pages_obj, font_obj, *page_and_content_objs]

    buf = bytearray(b"%PDF-1.4\n")
    offsets: List[int] = [0]
    for obj in all_objs:
        offsets.append(len(buf))
        buf.extend(obj)

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(all_objs) + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    buf.extend(
        f"trailer\n<< /Size {len(all_objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(buf)


def get_sample_paper_pdf_bytes() -> bytes:
    pages = [
        [
            "Positional Recall in Long-Context Language Models: A Diagnostic Study",
            "Authors: A. Patel, M. Chen, S. Alvarez (2025)",
            "",
            "Abstract: Modern large language models support long context windows, yet their",
            "ability to use relevant information placed in the middle of long inputs remains",
            "uneven. In this controlled diagnostic evaluation, we vary the position of the",
            "gold-standard answer document across 20 retrieved passages while holding total",
            "context length fixed. We observe a clear U-shaped accuracy curve: models achieve",
            "76% accuracy when the answer appears at position 1 and 75% at position 20, but",
            "drop to 46% when the answer is buried at position 10 in the middle.",
            "",
            "1. Motivation",
            "Retrieval-augmented systems routinely stuff 15 to 30 candidate documents into a",
            "single prompt. Engineers assume models treat every token position equally.",
            "However, silent failures in the middle of prompts cause missed citations and errors.",
        ],
        [
            "2. Related Work and Research Gap",
            "Prior benchmarks report overall long-context perplexity or average QA scores.",
            "Those aggregate metrics hide where inside the prompt failures occur. There was",
            "no controlled diagnostic isolating document position from document count.",
            "",
            "3. Methodology and Controlled Setup",
            "We construct a synthetic multi-document question answering task with 20 passages.",
            "Each prompt contains 19 distractor passages and 1 target passage containing the",
            "exact answer. We evaluate accuracy across all 20 positions under identical decoding.",
            "",
            "4. Results and Evidence",
            "Across tested models, recall is highest at the beginning (76%) and end (75%)",
            "of the context window, forming a pronounced U-shaped curve with a 30-point",
            "drop in the middle (46% at position 10). Adding more distractors further widens",
            "the middle-position gap.",
        ],
        [
            "5. Limitations and Scope",
            "Our study uses controlled multi-document QA rather than open-ended synthesis.",
            "Results are measured on specific model checkpoints and may differ with",
            "specialized long-context fine-tuning or alternative attention mechanisms.",
            "",
            "6. Practical Implications",
            "When building retrieval-augmented pipelines, placing highest-ranked evidence",
            "near the start or end of the prompt—or limiting distractor count—improves",
            "reliability without retraining the underlying model.",
        ],
    ]
    return build_minimal_pdf(pages)
