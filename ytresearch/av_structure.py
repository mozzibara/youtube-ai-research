"""Conservative revision and geometry sidecar; no semantic model calls."""
from __future__ import annotations

import re

CODE_PREFIX = re.compile(r"^\s*(?:def |class |import |from |SELECT |function |const |return |#include)")


def overlap(a,b):
    """Unique exact suffix/prefix overlap; ambiguous single line is not merged."""
    matches=[n for n in range(2,min(len(a),len(b))+1) if a[-n:]==b[:n]]
    return matches[0] if len(matches)==1 else 0


def structures(index,events):
    by_frame={}
    for item in events:
        by_frame.setdefault(item["frame_id"],[]).append(item)
    revisions=[]
    screens=[]
    previous=None
    last_code=None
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
            continue
        lines=screen["structured_content"]["lines"]
        texts=[l["text"] for l in lines]
        # Preserve geometry and raw visible lines, never invent indentation.
        if any(CODE_PREFIX.search(x) for x in texts):
            left=min(l["bbox"][0] for l in lines)
            record={"frame_id":fid,"time_ms":frame["time_ms"],
                    "evidence_item":screen["item_id"],"lines":[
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
    return {"schema":"av_structure_candidates_v1","screen_states":screens,
            "code_views":revisions,"review_required":True,
            "semantic_actions_verified":False,"full_code_reconstructed":False,
            "specialized_formula_table_chart_recognition_verified":False}
