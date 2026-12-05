"""Conservative local typed evidence sidecar; no semantic model calls."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

CODE_PREFIX = re.compile(r"^\s*(?:def |class |import |from |SELECT |function |const |return |#include)")
FORMULA = re.compile(r"[A-Za-z0-9α-ωΑ-Ω\s=+\-*/^().,×÷≤≥≠±√∑∫]+")
SYMBOLS = {"×":r"\times ","÷":r"\div ","≤":r"\le ","≥":r"\ge ",
           "≠":r"\ne ","±":r"\pm ","α":r"\alpha ","β":r"\beta ",
           "γ":r"\gamma ","θ":r"\theta ","λ":r"\lambda ","μ":r"\mu ",
           "π":r"\pi ","σ":r"\sigma ","Δ":r"\Delta "}
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?\Z")


def overlap(a,b):
    """Unique exact suffix/prefix overlap; ambiguous single line is not merged."""
    matches=[n for n in range(2,min(len(a),len(b))+1) if a[-n:]==b[:n]]
    return matches[0] if len(matches)==1 else 0


def formula_candidate(raw):
    """Literal linear math candidate only; no inferred fraction or superscript."""
    if len(raw)>500 or not FORMULA.fullmatch(raw) or not re.search(r"[=≤≥≠±×÷]",raw):
        return None
    # OCR does not recover a two-dimensional formula layout. Refuse
    # structural notation rather than silently assign operator scope.
    if any(c in raw for c in "^√∑∫") or any(
            ord(c)>127 and not c.isspace() and c not in SYMBOLS for c in raw):
        return None
    depth=0
    for char in raw:
        if char=="(":
            depth+=1
        elif char==")":
            depth-=1
        if depth<0:
            return None
    if depth:
        return None
    return "".join(SYMBOLS.get(c,c) for c in raw)


def cells_for(line):
    groups=[]
    for word in line["words"]:
        x,y,w,h=word["bbox"]
        if not groups or x-groups[-1][-1]["bbox"][0]-groups[-1][-1]["bbox"][2]>20:
            groups.append([])
        groups[-1].append(word)
    out=[]
    for group in groups:
        x=min(w["bbox"][0] for w in group)
        y=min(w["bbox"][1] for w in group)
        right=max(w["bbox"][0]+w["bbox"][2] for w in group)
        bottom=max(w["bbox"][1]+w["bbox"][3] for w in group)
        out.append({"text":" ".join(w["text"] for w in group),
                    "bbox":[x,y,right-x,bottom-y]})
    return out


def table_candidate(lines):
    rows=[cells_for(l) for l in lines]
    rows=[row for row in rows if len(row)>=2]
    if len(rows)<3 or len({len(row) for row in rows})!=1:
        return None
    # Require approximately aligned starts, rather than treating any
    # repeated whitespace as a verified table grid.
    columns=len(rows[0])
    for j in range(columns):
        xs=[r[j]["bbox"][0] for r in rows]
        if max(xs)-min(xs)>12:
            return None
    return {"rows":rows,"column_count":columns,"grid_verified":False,
            "row_spans":None,"column_spans":None,"header_verified":False}


def chart_ticks(lines):
    """Observed numeric labels only; no axis assignment or digitized series."""
    found=[]
    for line in lines:
        for word in line["words"]:
            text=word["text"]
            if not NUMBER.fullmatch(text) or len(text)>64:
                continue
            try:
                value=Decimal(text)
            except InvalidOperation:
                continue
            if value.is_finite():
                found.append({"text":text,"decimal":str(value),"bbox":word["bbox"]})
    return found


def diagram_arrows(lines):
    """Only directly observed inline labels and arrows; no inferred edges."""
    result=[]
    for line in lines:
        match=re.fullmatch(r"\s*([^←→↔]+?)\s*(→|←|↔)\s*([^←→↔]+?)\s*",line["text"])
        if match:
            left,arrow,right=match.groups()
            if left.strip() and right.strip():
                result.append({"left_label":left.strip(),"symbol":arrow,
                               "right_label":right.strip(),"bbox":line["bbox"],
                               "connection_verified":False})
    return result


def structures(index,events):
    by_frame={}
    for item in events:
        by_frame.setdefault(item["frame_id"],[]).append(item)
    revisions,screens,slides,formulas,tables,charts,diagrams=[],[],[],[],[],[],[]
    previous=None
    last_code=None
    last_slide=None
    for frame in index["frames"]:
        fid=frame["id"]
        items=by_frame.get(fid,[])
        screen=next((x for x in items if x["type"]=="SCREEN_TEXT"),None)
        if previous is None or frame["sha256"]!=previous["sha256"]:
            screens.append({"frame_id":fid,"time_ms":frame["time_ms"],
                            "previous_frame_id":previous["id"] if previous else None,
                            "type":"OBSERVED_SCREEN_STATE","action_semantics":None})
        previous=frame
        if screen is None:
            last_code=None
            last_slide=None
            continue
        lines=screen["structured_content"]["lines"]
        texts=[l["text"] for l in lines]
        common={"frame_id":fid,"time_ms":frame["time_ms"],
                "frame_sha256":frame["sha256"],"evidence_item":screen["item_id"],
                "review_required":True}
        if any(CODE_PREFIX.search(x) for x in texts):
            left=min(l["bbox"][0] for l in lines)
            record={**common,"lines":[
                        {"text":l["text"],"left_offset_px":l["bbox"][0]-left,
                         "bbox":l["bbox"]} for l in lines],
                    "indentation_verified":False,"file_identity_verified":False,
                    "scroll_overlap_lines":0,"previous_candidate":None}
            if last_code is not None:
                n=overlap(last_code[1],texts)
                if n:
                    record["scroll_overlap_lines"]=n
                    record["previous_candidate"]=last_code[0]
            revisions.append(record)
            last_code=(fid,texts)
        else:
            last_code=None
        if any(x["type"]=="SLIDE" for x in items):
            same_title=last_slide is not None and texts[0]==last_slide[1][0]
            slides.append({**common,"title_candidate":texts[0],
                           "visible_lines":texts,"previous_candidate":last_slide[0] if same_title else None,
                           "change_candidate":same_title and texts!=last_slide[1],
                           "slide_identity_verified":False})
            last_slide=(fid,texts)
        else:
            last_slide=None
        for x in items:
            if x["type"]=="FORMULA":
                formulas.append({**common,"formula_item":x["item_id"],"bbox":x["bbox"],
                                 "raw":x["raw_content"],"latex_candidate":formula_candidate(x["raw_content"]),
                                 "layout_verified":False,"symbol_accuracy_verified":False})
        table=table_candidate(lines)
        if table is not None:
            tables.append({**common,**table})
        if any(x["type"]=="CHART" for x in items):
            charts.append({**common,"observed_text":texts,"numeric_label_candidates":chart_ticks(lines),
                           "axis_calibrated":False,"series":None,"axis_assignment_verified":False})
        for arrow in diagram_arrows(lines):
            diagrams.append({**common,**arrow})
    return {"schema":"av_structure_candidates_v2","screen_states":screens,
            "code_views":revisions,"slide_views":slides,"formula_candidates":formulas,
            "table_candidates":tables,"chart_candidates":charts,"diagram_arrow_candidates":diagrams,
            "review_required":True,"semantic_actions_verified":False,
            "full_code_reconstructed":False,
            "specialized_formula_table_chart_recognition_verified":False}
