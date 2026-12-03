"""Local OCR adapter and conservative typed visual candidates (review required)."""
from __future__ import annotations

import csv
from io import StringIO
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import av_source as s
from . import research_batch as b

KINDS = {"SCREEN_TEXT", "SLIDE", "CODE", "TERMINAL", "FORMULA",
         "TABLE", "CHART", "DIAGRAM", "SCREEN_CHANGE"}
MAX_TSV = 4 * 1024**2


def box(value, width, height):
    s.need(isinstance(value, list) and len(value) == 4 and
           all(type(x) is int for x in value), "AV_BBOX_INVALID")
    x, y, w, h = value
    s.need(x >= 0 and y >= 0 and w > 0 and h > 0 and x+w <= width and y+h <= height,
           "AV_BBOX_OUTSIDE_FRAME")
    return value


def parse_tsv(raw, width, height):
    s.need(len(raw) <= MAX_TSV, "AV_OCR_OUTPUT_LIMIT")
    reader = csv.DictReader(StringIO(raw.decode("utf-8", "strict")), delimiter="\t")
    fields = ["level", "page_num", "block_num", "par_num", "line_num",
              "word_num", "left", "top", "width", "height", "conf", "text"]
    s.need(reader.fieldnames == fields, "AV_OCR_TSV_SCHEMA")
    words = []
    for row in reader:
        s.need(None not in row and all(v is not None for v in row.values()), "AV_OCR_TSV_ROW")
        if row["level"] != "5" or not row["text"].strip():
            continue
        coords = box([int(row[k]) for k in ("left","top","width","height")], width, height)
        conf = float(row["conf"])
        s.need(math.isfinite(conf) and -1 <= conf <= 100, "AV_OCR_CONFIDENCE")
        words.append({"text": row["text"], "bbox": coords, "confidence": conf,
                      "line": [int(row[k]) for k in ("page_num","block_num","par_num","line_num")]})
        s.need(len(words) <= 20000, "AV_OCR_WORD_LIMIT")
    return words


def union(words):
    x = min(w["bbox"][0] for w in words)
    y = min(w["bbox"][1] for w in words)
    return [x, y, max(w["bbox"][0]+w["bbox"][2] for w in words)-x,
            max(w["bbox"][1]+w["bbox"][3] for w in words)-y]


def item(frame, kind, raw, structured, bbox, origin):
    s.need(kind in KINDS and isinstance(raw, str) and len(raw) <= 200000,
           "AV_VISUAL_ITEM_INVALID")
    body = {"type": kind, "frame_id": frame["id"], "frame_sha256": frame["sha256"],
            "time_ms": frame["time_ms"], "bbox": box(bbox, frame["width"], frame["height"]),
            "raw_content": raw, "structured_content": structured, "origin": origin,
            "review_required": True, "completeness": "UNVERIFIED_VISIBLE_CANDIDATE"}
    return {"item_id": b.digest(b.json_bytes(body)), **body}


def candidates(frame, words):
    """Keep OCR words/geometry; inferred categories are hints, not truth."""
    full = [0,0,frame["width"],frame["height"]]
    if not words:
        return [item(frame, "SCREEN_CHANGE", "", {"reason":"NO_OCR_TEXT_RECOGNIZED"},
                     full, "LOCAL_OBSERVATION")]
    groups = {}
    for word in words:
        groups.setdefault(tuple(word["line"]), []).append(word)
    lines = []
    for line in groups.values():
        line.sort(key=lambda w:w["bbox"][0])
        lines.append({"text":" ".join(w["text"] for w in line), "bbox":union(line),
                      "words":line})
    lines.sort(key=lambda l:(l["bbox"][1],l["bbox"][0]))
    text = "\n".join(l["text"] for l in lines)
    out = [item(frame,"SCREEN_TEXT",text,{"lines":lines,"whitespace_exact":False},
                union(words),"OCR")]
    for line in lines:
        raw = line["text"]
        if re.search(r"^\s*(?:def |class |import |from |SELECT |SELECT\*|function |const |return |#include)", raw):
            out.append(item(frame,"CODE",raw,{"visible_line_only":True,"indentation_verified":False},
                            line["bbox"],"OCR_HEURISTIC"))
        if re.search(r"^\s*(?:PS>|[$>]\s|pip |git |python |curl )",raw):
            out.append(item(frame,"TERMINAL",raw,{"executed":False},line["bbox"],"OCR_HEURISTIC"))
        if re.search(r"[=∑√∫±≤≥]",raw) and re.search(r"[0-9∑√∫]",raw):
            out.append(item(frame,"FORMULA",raw,{"latex":None,"symbol_accuracy_verified":False},
                            line["bbox"],"OCR_HEURISTIC"))
    # Candidate table: repeated large horizontal whitespace creates cell
    # groups. Do not infer cell spans, missing values, or exact row alignment.
    rows = []
    for line in lines:
        cells = []
        for word in line["words"]:
            if not cells or word["bbox"][0]-cells[-1][-1]["bbox"][0]-cells[-1][-1]["bbox"][2] > 20:
                cells.append([])
            cells[-1].append(word)
        if len(cells) >= 2:
            rows.append([" ".join(w["text"] for w in cell) for cell in cells])
    if len(rows) >= 3 and len({len(row) for row in rows}) == 1:
        out.append(item(frame,"TABLE",text,{"rows":rows,"grid_verified":False},
                        union(words),"OCR_HEURISTIC"))
    # A possible slide or chart is only a label-based candidate.
    if len(lines) >= 2:
        out.append(item(frame,"SLIDE",text,{"title_candidate":lines[0]["text"],
                        "slide_boundary_verified":False},union(words),"OCR_HEURISTIC"))
    if re.search(r"(?i)\b(?:axis|legend|chart|epoch|loss|accuracy)\b",text):
        out.append(item(frame,"CHART",text,{"labels_candidate":text,"series":None,
                        "axis_calibrated":False},union(words),"OCR_HEURISTIC"))
    return out


def tesseract(frame_path, *, language="eng", psm=None):
    """Explicitly requested installed local engine only; never installs weights."""
    s.need(re.fullmatch(r"[a-z]{3}(?:\+[a-z]{3}){0,3}",language) is not None, "AV_OCR_LANGUAGE")
    exe = shutil.which("tesseract")
    s.need(exe is not None, "AV_TESSERACT_NOT_INSTALLED")
    s.need(psm is None or (type(psm) is int and psm==7), "AV_OCR_PSM")
    cmd=[exe,str(frame_path),"stdout","-l",language]
    if psm is not None:
        cmd.extend(["--psm",str(psm)])
    cmd.append("tsv")
    with tempfile.TemporaryFile() as stdout:
        proc = subprocess.run(cmd,
                              stdin=subprocess.DEVNULL,stdout=stdout,stderr=subprocess.DEVNULL,
                              timeout=60,check=False)
        s.need(proc.returncode == 0, "AV_OCR_FAILED")
        stdout.seek(0)
        raw = stdout.read(MAX_TSV+1)
    s.need(len(raw) <= MAX_TSV, "AV_OCR_OUTPUT_LIMIT")
    return raw


def extract(root, base, index, *, ocr=False, language="eng", checkpoint=None):
    s.need(type(ocr) is bool, "AV_OCR_CONSENT")
    records, missing = [], []
    cached = {}
    raw_total, record_total = 0, 0
    for frame in index["frames"]:
        if not ocr:
            missing.append({"frame_id":frame["id"],"reason":"OCR_NOT_REQUESTED"})
            continue
        cached_path = cached.get(frame["sha256"])
        saved = checkpoint.read_ocr(frame) if checkpoint is not None else None
        raw = (saved if saved is not None else
               b.read_bytes(b.safe_path(root,base/cached_path),limit=MAX_TSV)
               if cached_path else tesseract(b.safe_path(root,base/frame["path"]),language=language))
        raw_total += len(raw)
        s.need(raw_total <= 64*1024**2,"AV_OCR_TOTAL_BYTES_LIMIT")
        words = parse_tsv(raw,frame["width"],frame["height"])
        raw_name = frame["id"] + ".tsv"
        b.write_once(root,base/"ocr"/raw_name,raw)
        rec = {"frame_id":frame["id"],"raw_sha256":b.digest(raw),
               "raw_path":"ocr/"+raw_name,"items":candidates(frame,words)}
        cached[frame["sha256"]] = rec["raw_path"]
        record_total += len(b.json_bytes(rec))
        s.need(record_total <= 16*1024**2,"AV_OCR_RECORD_TOTAL_LIMIT")
        if checkpoint is not None:
            checkpoint.seal_ocr(frame,rec)
        records.append(rec)
        if not words:
            missing.append({"frame_id":frame["id"],"reason":"NO_OCR_TEXT_RECOGNIZED"})
    return {"schema":"av_visual_candidates_v1","ocr_requested":ocr,
            "language":language if ocr else None,
            "engine":"TESSERACT_LOCAL" if ocr else None,
            "records":records,"missing":missing,"visual_completeness_verified":False}
