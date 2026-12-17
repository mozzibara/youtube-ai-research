"""Read-only audiovisual quality evaluation; never grants live authority.

Score a sealed bundle against a separately supplied, source-bound gold file.
Synthetic marker recall is not semantic event recall; candidate metrics are
not specialist recognition or independently authenticated human gold.
"""
from __future__ import annotations

import argparse
import json
import unicodedata
import math
import re
from collections import Counter
from itertools import zip_longest

from . import research_batch as b, av_source as s, av_checkpoint as c
from .wp6_workspace import COMPLETE

KINDS=("slide","code","formula","table","chart_labels","chart_series","diagram")
LIMIT=64*1024**2
SPECIALIST_KINDS=("terminal","table_spans","chart_axis_labels","chart_points")


def norm(text):
    return " ".join(unicodedata.normalize("NFC",text).split())


def edit_distance(a,z):
    # Bounded evaluation complexity; explicit error rather than truncation.
    s.need(len(a)*len(z)<=20_000_000 and max(len(a),len(z))<=200000,
           "AV_QUALITY_DISTANCE_LIMIT")
    if len(a)<len(z):
        a,z=z,a
    row=list(range(len(z)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(z,1):
            nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]


def text_stats(pairs):
    raw_n=raw_e=norm_n=norm_e=word_n=word_e=0
    for a,z in pairs:
        raw_n+=len(a);raw_e+=edit_distance(a,z)
        an,zn=norm(a),norm(z)
        norm_n+=len(an);norm_e+=edit_distance(an,zn)
        aa,zz=an.split(),zn.split()
        word_n+=len(aa);word_e+=edit_distance(aa,zz)
    return {"reference_chars":raw_n,"raw_edits":raw_e,"raw_cer":raw_e/raw_n if raw_n else None,
            "normalized_chars":norm_n,"normalized_edits":norm_e,
            "normalized_cer":norm_e/norm_n if norm_n else None,
            "reference_words":word_n,"word_edits":word_e,"wer":word_e/word_n if word_n else None}


def exact_stats(pairs):
    # Position-sensitive exact units. Missing or surplus units are not
    # hidden by a set, duplicates, normalization, or a best-of-frame search.
    expected=predicted=correct=0
    for a,z in pairs:
        expected+=len(a);predicted+=len(z)
        correct+=sum(x==y for x,y in zip(a,z))
    return {"expected":expected,"predicted":predicted,"correct":correct,
            "missing_or_wrong":expected-correct,"extra_or_wrong":predicted-correct,
            "recall":correct/expected if expected else None,
            "precision":correct/predicted if predicted else None}


def table_units(rows):
    s.need(all(isinstance(row,list) and len(row)<=10000 for row in rows),
           "AV_QUALITY_TABLE_SCHEMA")
    return [(i,j,cell) for i,row in enumerate(rows) for j,cell in enumerate(row)]


def table_stats(pairs):
    # Compare by explicit row/column key, not flattened list position.
    # Short rows must not shift every later row's otherwise correct cells.
    expected=predicted=correct=0
    for a,z in pairs:
        gold={(i,j):cell for i,j,cell in table_units(a)}
        actual={(i,j):cell for i,j,cell in table_units(z)}
        expected+=len(gold);predicted+=len(actual)
        correct+=sum(gold[key]==actual[key] for key in gold.keys() & actual.keys())
    return {"expected":expected,"predicted":predicted,"correct":correct,
            "missing_or_wrong":expected-correct,"extra_or_wrong":predicted-correct,
            "recall":correct/expected if expected else None,
            "precision":correct/predicted if predicted else None}


def validate_gold(gold,source):
    s.need(gold["schema"]=="av_gold_v1" and
           gold["source_sha256"]==source["visual"]["sha256"] and
           gold["duration_ms"]==source["duration_ms"],"AV_GOLD_SOURCE_MISMATCH")
    end=0
    ids=set()
    s.need(0<len(gold["windows"])<=1000,"AV_GOLD_WINDOW_COUNT")
    for row in gold["windows"]:
        s.need(type(row["start_ms"]) is int and type(row["end_ms"]) is int and
               row["start_ms"]==end and end<row["end_ms"]<=source["duration_ms"] and
               isinstance(row["id"],str) and row["id"] not in ids and
               isinstance(row["text"],str) and len(row["text"])<=20000 and
               isinstance(row["expected"],dict) and
               set(row["expected"])<=set(KINDS+SPECIALIST_KINDS) and
               all(isinstance(x,list) and len(x)<=10000 for x in row["expected"].values()),
               "AV_GOLD_WINDOW_INVALID")
        if "salient_text" in row:
            s.need(isinstance(row["salient_text"],list) and 0<len(row["salient_text"])<=200 and all(isinstance(x,str) and norm(x) for x in row["salient_text"]),"AV_GOLD_SALIENT_TEXT")
        if "chart_points" in row["expected"]:
            s.need(type(row.get("chart_pixel_tolerance")) in (int,float) and 0<row["chart_pixel_tolerance"]<=10 and all(isinstance(x,list) and len(x)==3 and type(x[0]) is int and x[0]>=0 and all(type(v) in (int,float) and math.isfinite(v) for v in x[1:]) for x in row["expected"]["chart_points"]),"AV_GOLD_CHART_TOLERANCE")
        ids.add(row["id"]);end=row["end_ms"]
    s.need(end==source["duration_ms"],"AV_GOLD_COVERAGE")
    s.need(gold["speech_applicability"] in ("NO_AUDIO_STREAM","REFERENCE_REQUIRED"),
           "AV_GOLD_SPEECH_SCOPE")
    if gold["speech_applicability"]=="NO_AUDIO_STREAM":
        s.need(source["audio_status"]=="NO_AUDIO_STREAM" and gold["speech"]==[],
               "AV_GOLD_SPEECH_SCOPE")
    else:
        end=0
        for row in gold["speech"]:
            s.need(type(row["start_ms"]) is int and type(row["end_ms"]) is int and
                   row["start_ms"]==end and end<row["end_ms"]<=source["duration_ms"] and
                   isinstance(row["text"],str),"AV_GOLD_SPEECH_PARTITION")
            end=row["end_ms"]
        s.need(end==source["duration_ms"],"AV_GOLD_SPEECH_PARTITION")


def speech_score(gold,events):
    rows=[e for e in events if e["type"]=="SPEECH"]
    end=0
    for row in rows:
        s.need(type(row["start_ms"]) is int and type(row["end_ms"]) is int and
               row["start_ms"]==end and end<row["end_ms"]<=gold["duration_ms"],
               "AV_QUALITY_SPEECH_PARTITION")
        end=row["end_ms"]
    s.need(end==gold["duration_ms"],"AV_QUALITY_SPEECH_PARTITION")
    if gold["speech_applicability"]=="NO_AUDIO_STREAM":
        ok=all(r["state"]=="NO_AUDIO_STREAM" and r["text"] is None for r in rows)
        return {"applicability":"NO_AUDIO_STREAM","correct_silence":ok,
                "metrics":None,"missing_windows":0 if ok else len(rows)}
    # Only exact temporal partitions are scored. No invented word times.
    actual={(r["start_ms"],r["end_ms"]):r for r in rows}
    pairs=[];missing=0;noncomplete=0;matched=set()
    for g in gold["speech"]:
        key=(g["start_ms"],g["end_ms"])
        row=actual.get(key)
        text=row.get("text") if row else None
        if not isinstance(text,str) or (norm(g["text"]) and not norm(text)):
            missing+=1;text=""
        if row:
            matched.add(key)
            if row.get("state") not in COMPLETE:
                noncomplete+=1
        pairs.append((g["text"],text))
    unmatched=[r for k,r in actual.items() if k not in matched]
    pairs.extend(("",r["text"] or "") for r in unmatched)
    return {"applicability":"REFERENCE_REQUIRED","metrics":text_stats(pairs),
            "missing_windows":missing,"noncomplete_windows":noncomplete,
            "unmatched_prediction_windows":len(unmatched)}


def speech_threshold(speech):
    # Text fidelity and completion are distinct. A partial result may
    # have a low CER, but it is not a completed transcription.
    metrics=speech["metrics"]
    return (metrics is not None and metrics["normalized_cer"] is not None and
            metrics["normalized_cer"]<=0.10 and speech["missing_windows"]==0 and
            speech.get("noncomplete_windows",0)==0 and
            speech.get("unmatched_prediction_windows",0)==0)


def paddle_frame(side,fid):
    rows=[r["projection"] for r in side.get("frames",[]) if r["frame_id"]==fid]
    s.need(len(rows)<=1,"AV_QUALITY_DUPLICATE_FRAME")
    return rows[0] if rows else None


def paddle_units(p):
    out={k:[] for k in KINDS+SPECIALIST_KINDS}
    if p is None:return out
    out["slide"]=[r["text"] for r in p["slide"]]
    # Unanchored indentation remains a wrong/incomplete line, not success.
    out["code"]=[r["visible_line"] for r in p["code"]]
    out["terminal"]=[r["text"] for r in p["terminal"]]
    out["formula"]=[v for r in p["formula"] for v in r["latex_candidates"]]
    for t in p["table"]:
        cells=t["cells"]
        rows=[[None]*max(c["column"]+c["colspan"] for c in cells) for _ in range(max(c["row"]+c["rowspan"] for c in cells))]
        for c in cells:
            rows[c["row"]][c["column"]]=c["text"]
            out["table_spans"].append([c["row"],c["column"],c["rowspan"],c["colspan"],c["text"]])
        out["table"].extend(rows)
    index=0
    for c in p["chart"]:
        out["chart_labels"].extend(r["text"] for r in c["labels"])
        for plot in c["plots"]:
            for axis in ("x","y"):
                out["chart_axis_labels"].extend([index,axis,r["text"]] for r in plot[axis+"_ticks"])
            for point in plot["series"]:
                out["chart_series"].append([index,point["x_label"],point["y_estimate"]])
                out["chart_points"].append({"plot":index,"point":point,"x_fit":plot["x_fit"],
                                            "y_fit":plot["y_fit"],"scale":plot["scale"]})
            index+=1
    for diagram in p["diagram"]:
        out["diagram"].extend([r["from"],r["symbol"],r["to"]] for r in diagram["links"])
    return out


def counts(expected,predicted,correct):
    return {"expected":expected,"predicted":predicted,"correct":correct,
            "missing_or_wrong":expected-correct,"extra_or_wrong":predicted-correct,
            "recall":correct/expected if expected else None,"precision":correct/predicted if predicted else None}


def multiset_stats(pairs):
    # Exact positions/spans/axis IDs are part of each typed unit. Duplicates
    # remain penalized; ordering of independently located cells is irrelevant.
    n=m=hits=0
    for a,z in pairs:
        aa=Counter(tuple(x) if isinstance(x,list) else x for x in a)
        zz=Counter(tuple(x) if isinstance(x,list) else x for x in z)
        n+=len(a);m+=len(z);hits+=sum((aa&zz).values())
    return counts(n,m,hits)


def chart_label_stats(pairs, *, selected):
    # Selected Gold chart labels are unlocated strings; extraction enumerates
    # OCR boxes in screen order, not plot-major order. Compare exact text and
    # multiplicity within each window; retain ordered scores separately.
    # Axis/plot binding is still evaluated by chart_axis_labels and points.
    return multiset_stats(pairs) if selected else exact_stats(pairs)


def latex_tokens(value):
    # Keep structural controls, braces, separators and matrix shape.
    # Only presentation whitespace is ignored; no semantic rewrite.
    return re.findall(r'\\[A-Za-z]+|\\.|[^\s]',value)


def formula_token_stats(pairs):
    n=m=hits=0
    for a,z in pairs:
        for x,y in zip_longest(a,z,fillvalue=""):
            aa,zz=latex_tokens(x),latex_tokens(y)
            s.need(len(aa)*len(zz)<=20_000_000,"AV_FORMULA_TOKEN_LIMIT")
            row=[0]*(len(zz)+1)
            for v in aa:
                nxt=[0]
                for j,w in enumerate(zz,1):nxt.append(row[j-1]+1 if v==w else max(row[j],nxt[-1]))
                row=nxt
            n+=len(aa);m+=len(zz);hits+=row[-1]
    return counts(n,m,hits)


def chart_point_stats(pairs):
    n=m=hits=0;errors=[]
    for expected,actual,tolerance in pairs:
        n+=len(expected);m+=len(actual);used=set()
        for plot,x,y in expected:
            matches=[(i,r) for i,r in enumerate(actual) if i not in used and r["plot"]==plot and r["point"]["x_label"]==x]
            if len(matches)!=1:continue
            i,r=matches[0];used.add(i)
            if r["scale"]=="log10" and y<=0:continue
            xs,xi=r["x_fit"];ys,yi=r["y_fit"]
            if not xs or not ys:continue
            xp=(x-xi)/xs;yp=((math.log10(y) if r["scale"]=="log10" else y)-yi)/ys
            px,py=r["point"]["pixel"]
            error=max(abs(px-xp),abs(py-yp))
            errors.append(error);hits+=int(error<=tolerance)
    return {**counts(n,m,hits),"pixel_errors":errors,
            "calibration_candidate_only":True,"broad_uncertainty_interval_not_used_to_pass":True}


def selected_reference_gaps(windows):
    """Do not let pooled specialist gold replace missing reference windows."""
    gaps=[]
    for row in windows:
        expected=row["expected"]
        table=expected.get("table",[])
        spans=expected.get("table_spans",[])
        if table:
            anchors=Counter((i,j,value) for i,j,value in table_units(table) if value is not None)
            # The explicit span reference must include every visible anchor.
            # None padding in the legacy grid is not an invented cell.
            if (not anchors or any(not isinstance(v,list) or len(v)!=5 for v in spans) or
                    Counter((v[0],v[1],v[4]) for v in spans)!=anchors):
                gaps.append({"window_id":row["id"],"kind":"table_spans"})
        series=expected.get("chart_series",[])
        points=expected.get("chart_points",[])
        if series and Counter(tuple(v) for v in series)!=Counter(tuple(v) for v in points):
            gaps.append({"window_id":row["id"],"kind":"chart_points"})
    return gaps


def selected_applicability(types, specialist_metrics):
    """No absent applicable denominator passes. Inapplicable fixture types
    are explicitly excluded, not claimed as accepted corpus coverage."""
    na=[]
    for k,v in types.items():
        if v["expected"]==0 and v["predicted"]==0:na.append(k+"_exact")
    if specialist_metrics["table_spans"]["expected"]:
        na.append("table_exact") # explicit cell coordinates and spans are authoritative
    if specialist_metrics["chart_points"]["expected"]:
        na.append("chart_series_exact") # calibrated pixel error, not float equality
    for k,v in specialist_metrics.items():
        needed={"formula_tokens":types["formula"]["expected"]+types["formula"]["predicted"],
                "table_spans":types["table"]["expected"]+types["table"]["predicted"],
                "chart_axis_labels":types["chart_labels"]["expected"]+types["chart_labels"]["predicted"],
                "chart_points":types["chart_series"]["expected"]+types["chart_series"]["predicted"],
                "terminal":0}[k]
        if v["expected"]==0 and v["predicted"]==0 and not needed:na.append(k+"_required")
    return sorted(set(na))


def projection(side, fid):
    if side.get("schema")=="av_structure_paddle_v1":
        units=paddle_units(paddle_frame(side,fid))
        return {k:units[k] for k in KINDS}
    def rows(key):
        return [x for x in side[key] if x["frame_id"]==fid]
    out={k:[] for k in KINDS}
    for x in rows("slide_views"):
        out["slide"].extend(x["visible_lines"])
    for x in rows("code_views"):
        out["code"].extend(l["text"] for l in x["lines"])
    for x in rows("formula_candidates"):
        if x["latex_candidate"] is not None:
            out["formula"].append(x["latex_candidate"])
    for x in rows("table_candidates"):
        out["table"].extend([[cell["text"] for cell in row] for row in x["rows"]])
    for x in rows("chart_candidates"):
        out["chart_labels"].extend(x["observed_text"])
        if x["series"] is not None:
            out["chart_series"].extend(x["series"])
    for x in rows("diagram_arrow_candidates"):
        out["diagram"].append([x["left_label"],x["symbol"],x["right_label"]])
    return out


def marker(root,base,frame,rgb):
    from PIL import Image
    s.need(isinstance(rgb,list) and len(rgb)==3 and
           all(type(x) is int and 0<=x<=255 for x in rgb),"AV_GOLD_MARKER")
    with Image.open(b.safe_path(root,base/frame["path"])) as im:
        actual=im.convert("RGB").getpixel((15,15))
    return max(abs(a-z) for a,z in zip(actual,rgb))<=12


def review_selected_projection(root,base,index,side):
    # Caller has already verified the original sealed bundle, including
    # the v1 projection against raw OCR and its native PNG. No Gold input.
    import io
    from PIL import Image
    from . import av_specialist as sp
    s.need(side.get("schema")=="av_structure_paddle_v1","AV_PADDLE_REVIEW_SOURCE_SCHEMA")
    rows=side["frames"];frames=index["frames"]
    s.need([r["frame_id"] for r in rows]==[f["id"] for f in frames],"AV_PADDLE_REVIEW_FRAME_COVERAGE")
    output=[];methods=Counter();missing=0
    for row,frame in zip(rows,frames):
        raw=b.read_bytes(b.safe_path(root,base/frame["path"]),limit=frame["size_bytes"])
        s.need(len(raw)==frame["size_bytes"] and b.digest(raw)==frame["sha256"]==row["frame_sha256"],
               "AV_PADDLE_REVIEW_FRAME_CHANGED")
        with Image.open(io.BytesIO(raw)) as image:
            s.need(image.size==(frame["width"],frame["height"]),"AV_PADDLE_REVIEW_FRAME_SIZE")
            candidate=sp.reproject_paddle_review_v2(row["projection"],image)
        output.append({**row,"projection":candidate})
        missing+=len(candidate["screen_literal_missing_regions"])
        methods.update(plot["calibration_review"] for chart in candidate["chart"] for plot in chart["plots"])
    return {**side,"frames":output},{"schema":sp.PADDLE_REVIEW_PROJECTION,
        "candidate_only":True,"original_bundle_unchanged":True,
        "missing_literal_formula_regions_all_retained_frames":missing,
        "chart_calibration_methods_all_retained_frames":dict(methods),
        "chart_spatial_assignment_verified":False}


def evaluate(root,key,gold,*,review_projection_v2=False):
    root,base,job=c.load(root,key)
    # Verifies original evidence hashes, canonical derived products and
    # immutable job contract. Does not run OCR, decoder or external tools.
    sealed=c.verify(root,key)
    source=c.read(root,base/"source.json")
    validate_gold(gold,source)
    index=c.read(root,base/"visual-index.json")
    timeline=c.read(root,base/"timeline.json")["events"]
    side=c.read(root,base/"structure.json")
    quality=c.read(root,base/"quality.json")
    frames=index["frames"]
    text_by_frame={x["frame_id"]:x["raw_content"] for x in timeline if x["type"]=="SCREEN_TEXT"}
    projection_review=None
    if review_projection_v2:
        side,projection_review=review_selected_projection(root,base,index,side)
        text_by_frame={r["frame_id"]:"\n".join(w["text"] for w in r["projection"]["screen_lines"]) for r in side["frames"]}
    pairs=[];typed={k:[] for k in KINDS};details=[];state_total=state_hit=0
    extra={k:[] for k in SPECIALIST_KINDS};salient_total=salient_hit=brief_total=brief_hit=0
    selected=side.get("schema")=="av_structure_paddle_v1"
    for row in gold["windows"]:
        # First retained observation in the independently defined interval,
        # never select the highest-scoring OCR output.
        frame=next((f for f in frames if row["start_ms"]<=f["time_ms"]<row["end_ms"]),None)
        fid=frame["id"] if frame else None
        text=text_by_frame.get(fid,"")
        observed=projection(side,fid) if frame else {k:[] for k in KINDS}
        pairs.append((row["text"],text))
        if selected:
            units=paddle_units(paddle_frame(side,fid))
            for kind in SPECIALIST_KINDS:
                if kind=="chart_points":
                    extra[kind].append((row["expected"].get(kind,[]),units[kind],row.get("chart_pixel_tolerance",2)))
                else:extra[kind].append((row["expected"].get(kind,[]),units[kind]))
        if "salient_text" in row:
            # Exact normalized visible reference lines at the predeclared first observation.
            # This is a text-state proxy, never semantic human attestation.
            hit_text=bool(frame and all(norm(x) in {norm(y) for y in text.splitlines()} for x in row["salient_text"]))
            if row["end_ms"]-row["start_ms"]>=1000:salient_total+=1;salient_hit+=int(hit_text)
            else:brief_total+=1;brief_hit+=int(hit_text)
        for kind in KINDS:
            typed[kind].append((row["expected"].get(kind,[]),observed[kind]))
        hit=None
        if "marker_rgb" in row:
            state_total+=1
            hit=bool(frame and marker(root,base,frame,row["marker_rgb"]))
            state_hit+=int(hit)
        details.append({"window_id":row["id"],"frame_id":fid,
                        "marker_match":hit,"text_present":bool(text),
                        "typed_expected_counts":{k:len(row["expected"].get(k,[])) for k in KINDS},
                        "typed_predicted_counts":{k:len(observed[k]) for k in KINDS}})
    screen=text_stats(pairs)
    types={k:exact_stats(z) for k,z in typed.items()}
    chart_labels_ordered=types["chart_labels"]
    types["chart_labels"]=chart_label_stats(typed["chart_labels"],selected=selected)
    table_rows=types["table"]
    types["table"]=table_stats(typed["table"])
    specialist_metrics={}
    if selected:
        specialist_metrics={"formula_tokens":formula_token_stats(typed["formula"]),
                            "terminal":exact_stats(extra["terminal"]),
                            "table_spans":multiset_stats(extra["table_spans"]),
                            "chart_axis_labels":multiset_stats(extra["chart_axis_labels"]),
                            "chart_points":chart_point_stats(extra["chart_points"])}
    speech=speech_score(gold,timeline)
    state_recall=state_hit/state_total if state_total else None
    # Strict proposed targets; cannot pass by omitting a class or abstaining.
    def ratio_ok(value,limit,minimum=False):
        return value is not None and (value>=limit if minimum else value<=limit)
    checks={"physical_partition":quality["physical_speech_partition_ms"]==gold["duration_ms"],
            "evidence_integrity":True,
            "screen_text_cer":ratio_ok(screen["normalized_cer"],0.05),
            "fixture_marker_recall":ratio_ok(state_recall,0.95,True),
            "speech_cer":speech_threshold(speech),
            "no_reported_timing_gap":not quality["timing_gaps_over_policy"]}
    for k,value in types.items():
        checks[k+"_exact"]=ratio_ok(value["recall"],0.95,True) and ratio_ok(value["precision"],0.95,True)
    reference_gaps=selected_reference_gaps(gold["windows"]) if selected else []
    if selected:
        checks["specialist_reference_coverage"]=not reference_gaps
        for k,value in specialist_metrics.items():checks[k+"_required"]=ratio_ok(value["recall"],0.95,True) and ratio_ok(value["precision"],0.95,True)
        checks["salient_text_state_recall"]=ratio_ok(salient_hit/salient_total if salient_total else None,0.95,True)
    failures=[k for k,value in checks.items() if not value]
    not_applicable=["speech_cer"] if speech["applicability"]=="NO_AUDIO_STREAM" else []
    if selected:
        not_applicable.extend(selected_applicability(types,specialist_metrics))
        if not state_total and salient_total:
            not_applicable.append("fixture_marker_recall")
    if speech["applicability"]=="NO_AUDIO_STREAM":
        checks["silent_source_consistency"]=speech["correct_silence"]
        failures=[k for k,value in checks.items() if not value]
    fixture_failures=[k for k in failures if k not in not_applicable]
    # Even a perfect fixture score is insufficient: gold provenance is not
    # independently attested, real representative sources and specialist
    # engines are missing, and actual speech/transport remains outside scope.
    blockers=["REPRESENTATIVE_HUMAN_GOLD_NOT_ATTESTED",
              "SPECIALIST_RECOGNITION_NOT_ACCEPTED","LONG_VIDEO_BENCHMARK_NOT_ACCEPTED",
              "ACTUAL_SPEECH_AND_PROVIDER_BOUNDARY_NOT_ACCEPTED"]
    return {"schema":"av_quality_report_v3" if selected else "av_quality_report_v2","job_id":key,
            **({"specialist_metrics":specialist_metrics,"specialist_reference_gaps":reference_gaps,"salient_text_state":{"expected":salient_total,"matched":salient_hit,"recall":salient_hit/salient_total if salient_total else None,"brief_expected":brief_total,"brief_matched":brief_hit,"semantic_recall_verified":False}} if selected else {}),
            "gold_sha256":b.digest(b.json_bytes(gold)),
            "bundle_manifest_sha256":b.digest(b.json_bytes(sealed)),
            "corpus":gold["corpus"],"evaluation_scope":"FIRST_RETAINED_FRAME_PER_GOLD_WINDOW",
            "screen_text":screen,"typed":types,"table_exact_rows":table_rows,"speech":speech,
            **({"chart_label_matching":"EXACT_TEXT_MULTISET_PER_WINDOW",
                "chart_labels_ordered":chart_labels_ordered,
                "chart_label_spatial_assignment_verified":False} if selected else {}),
            "fixture_marker":{"expected":state_total,"matched":state_hit,"recall":state_recall,
                              "semantic_recall_verified":False},
            "windows":details,"threshold_checks":checks,"failed_thresholds":failures,
            "fixture_not_applicable":sorted(set(not_applicable)),"fixture_failed_thresholds":fixture_failures,
            "fixture_thresholds_met":not fixture_failures and not review_projection_v2,"offline_exit_blockers":blockers,
            **({"projection_review":{**projection_review,"candidate_thresholds_met":not fixture_failures}} if review_projection_v2 else {}),
            "offline_product_exit":"BLOCKED","release":"HOLD","release_ready":False,
            "model_requests":0,"provider_usage":"UNKNOWN","live_execution_authorized":False}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",required=True)
    parser.add_argument("--job-id",required=True)
    parser.add_argument("--gold-root",required=True)
    parser.add_argument("--gold",default="gold.json")
    parser.add_argument("--review-projection-v2",action="store_true",help="Read-only candidate evaluation; never accepts or rewrites the sealed bundle")
    args=parser.parse_args(argv)
    try:
        root=b.safe_root(args.gold_root)
        gold=b.parse_json(b.read_bytes(b.safe_path(root,args.gold),limit=LIMIT))
        result=evaluate(args.root,args.job_id,gold,review_projection_v2=args.review_projection_v2)
    except Exception as exc:
        result={"status":"BLOCKED","failure_code":b.public_error_code(exc),
                "offline_product_exit":"BLOCKED","model_requests":0,"release":"HOLD"}
        print(json.dumps(result,sort_keys=True))
        return 1
    print(json.dumps(result,ensure_ascii=True,sort_keys=True))
    # An executed evaluation with unmet targets is explicitly nonzero.
    return 0 if result["fixture_thresholds_met"] else 2


if __name__=="__main__":
    raise SystemExit(main())
