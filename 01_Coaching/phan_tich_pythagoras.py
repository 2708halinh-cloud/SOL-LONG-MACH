"""Chuẩn hóa văn bản và tính chỉ số Pythagoras; dữ liệu nguồn luôn được giữ riêng."""
from __future__ import annotations
import argparse
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

VALUE_MAP = {}
for letters, value in (("AJS",1),("BKT",2),("CLU",3),("DMV",4),("ENW",5),("FOX",6),("GPY",7),("HQZ",8),("IR",9)):
    for letter in letters:
        VALUE_MAP[letter] = value

CODE_BLOCK = re.compile(r"```[\s\S]*?```|~~~[\s\S]*?~~~")
URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
MARKDOWN_LINK = re.compile(r"!?(\[[^\]]*\])\([^)]*\)")

def clean_text(text: str) -> str:
    """Bỏ code, URL, cú pháp Markdown và chữ số; Đ/đ→D/d; chỉ giữ A-Z."""
    text = CODE_BLOCK.sub(" ", text or "")
    text = URL.sub(" ", text)
    text = MARKDOWN_LINK.sub(r"\1", text)
    text = re.sub(r"[`*_>#~|\[\]{}()\-]", " ", text)
    text = text.replace("Đ", "D").replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = unicodedata.normalize("NFC", text).upper()
    return "".join(ch for ch in text if "A" <= ch <= "Z")

def pythagorean_counts(cleaned: str) -> dict[str, int]:
    counts = {str(i): 0 for i in range(1, 10)}
    for char in cleaned:
        value = VALUE_MAP.get(char)
        if value is not None:
            counts[str(value)] += 1
    return counts

def calculate_weights(text: str) -> dict[str, Any]:
    cleaned = clean_text(text)
    counts = Counter(cleaned)
    count_at = sum(counts[ch] for ch in "ABCDEFGHIJKLMNOPQRST")
    count_gx = sum(counts[ch] for ch in "GHIJKLMNOPQRSTUVWX")
    score_at = sum(counts[ch] * VALUE_MAP[ch] for ch in "ABCDEFGHIJKLMNOPQRST")
    score_gx = sum(counts[ch] * VALUE_MAP[ch] for ch in "GHIJKLMNOPQRSTUVWX")
    return {
        "cleaned_text": cleaned,
        "character_count": len(cleaned),
        "letter_counts": {chr(i): counts.get(chr(i), 0) for i in range(65, 91)},
        "pythagorean_counts": pythagorean_counts(cleaned),
        "count_A_T": count_at,
        "count_G_X": count_gx,
        "score_A_T": score_at,
        "score_G_X": score_gx,
        "W_freq": count_at / count_gx if count_gx else None,
        "W_score": score_at / score_gx if score_gx else None,
        "definition_note": "A-T và G-X chồng lấp tại G-T; Y-Z không thuộc nhóm nào. Tính đúng công thức nguồn, không coi hai nhóm là bổ sung."
    }

def analyze_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output = []
    for row in records:
        missing = [key for key in ("model", "prompt_id", "topic", "text") if key not in row]
        if missing:
            raise ValueError("Thiếu trường bắt buộc: " + ", ".join(missing))
        output.append({
            **{key: row[key] for key in ("model", "prompt_id", "topic")},
            **calculate_weights(row["text"])
        })
    return output

def main() -> None:
    parser = argparse.ArgumentParser(description="Phân tích văn bản đối chứng 01_Coaching")
    parser.add_argument("input", help="JSON hoặc JSONL có model,prompt_id,topic,text")
    parser.add_argument("output", help="Tệp JSON kết quả dẫn xuất")
    args = parser.parse_args()
    source = Path(args.input)
    if source.suffix.lower() == ".jsonl":
        records = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
    else:
        data = json.loads(source.read_text(encoding="utf-8"))
        records = data if isinstance(data, list) else data.get("records", [])
    result = {"schema": "01_COACHING_ANALYSIS_V1", "records": analyze_records(records)}
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
