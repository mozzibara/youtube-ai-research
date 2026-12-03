"""Read-only audiovisual quality evaluation; never grants live authority.

Score a sealed bundle against a separately supplied, source-bound gold file.
Synthetic marker recall is not semantic event recall; candidate metrics are
not specialist recognition or independently authenticated human gold.
"""
from __future__ import annotations

import argparse
import json
import unicodedata

from . import research_batch as b, av_source as s, av_checkpoint as c
from .wp6_workspace import COMPLETE

KINDS=("slide","code","formula","table","chart_labels","chart_series","diagram")
LIMIT=64*1024**2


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
               set(row["expected"])<=set(KINDS) and
               all(isinstance(x,list) and len(x)<=10000 for x in row["expected"].values()),
               "AV_GOLD_WINDOW_INVALID")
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


def projection(side, fid):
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


def evaluate(root,key,gold):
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
    pairs=[];typed={k:[] for k in KINDS};details=[];state_total=state_hit=0
    for row in gold["windows"]:
        # First retained observation in the independently defined interval,
        # never select the highest-scoring OCR output.
        frame=next((f for f in frames if row["start_ms"]<=f["time_ms"]<row["end_ms"]),None)
        fid=frame["id"] if frame else None
        text=text_by_frame.get(fid,"")
        observed=projection(side,fid) if frame else {k:[] for k in KINDS}
        pairs.append((row["text"],text))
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
    table_rows=types["table"]
    types["table"]=table_stats(typed["table"])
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
    failures=[k for k,value in checks.items() if not value]
    not_applicable=["speech_cer"] if speech["applicability"]=="NO_AUDIO_STREAM" else []
    if not_applicable:
        checks["silent_source_consistency"]=speech["correct_silence"]
        failures=[k for k,value in checks.items() if not value]
    fixture_failures=[k for k in failures if k not in not_applicable]
    # Even a perfect fixture score is insufficient: gold provenance is not
    # independently attested, real representative sources and specialist
    # engines are missing, and actual speech/transport remains outside scope.
    blockers=["REPRESENTATIVE_HUMAN_GOLD_NOT_ATTESTED",
              "SPECIALIST_RECOGNITION_NOT_ACCEPTED","LONG_VIDEO_BENCHMARK_NOT_ACCEPTED",
              "ACTUAL_SPEECH_AND_PROVIDER_BOUNDARY_NOT_ACCEPTED"]
    return {"schema":"av_quality_report_v2","job_id":key,
            "gold_sha256":b.digest(b.json_bytes(gold)),
            "bundle_manifest_sha256":b.digest(b.json_bytes(sealed)),
            "corpus":gold["corpus"],"evaluation_scope":"FIRST_RETAINED_FRAME_PER_GOLD_WINDOW",
            "screen_text":screen,"typed":types,"table_exact_rows":table_rows,"speech":speech,
            "fixture_marker":{"expected":state_total,"matched":state_hit,"recall":state_recall,
                              "semantic_recall_verified":False},
            "windows":details,"threshold_checks":checks,"failed_thresholds":failures,
            "fixture_not_applicable":not_applicable,"fixture_failed_thresholds":fixture_failures,
            "fixture_thresholds_met":not fixture_failures,"offline_exit_blockers":blockers,
            "offline_product_exit":"BLOCKED","release":"HOLD","release_ready":False,
            "model_requests":0,"provider_usage":"UNKNOWN","live_execution_authorized":False}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",required=True)
    parser.add_argument("--job-id",required=True)
    parser.add_argument("--gold-root",required=True)
    parser.add_argument("--gold",default="gold.json")
    args=parser.parse_args(argv)
    try:
        root=b.safe_root(args.gold_root)
        gold=b.parse_json(b.read_bytes(b.safe_path(root,args.gold),limit=LIMIT))
        result=evaluate(args.root,args.job_id,gold)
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
