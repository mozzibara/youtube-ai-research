"""Generate a redistributable local visual benchmark and separate gold.

Only synthetic content, no network, no OCR/ASR/provider invocation.
The marker is a fixture state identifier, not a semantic-recognition target.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess

from . import research_batch as b, av_source as s

WIDTH,HEIGHT=640,360
STATE_MS=2000
COLORS=[(220,20,40),(20,160,40),(20,40,220),(200,160,20),
        (140,20,160),(20,160,160),(100,80,30),(80,80,160)]

# Hand-authored ground truth, independent of OCR and production heuristics.
CASES=[
    {"id":"slide","lines":["HTTP basics","Request and response"],
     "expected":{"slide":["HTTP basics","Request and response"]}},
    {"id":"reveal","lines":["HTTP basics","Request and response","Status 200"],
     "expected":{"slide":["HTTP basics","Request and response","Status 200"]}},
    {"id":"code","lines":["def run():","    return 2"],
     "expected":{"code":["def run():","    return 2"]}},
    {"id":"formula","lines":["x = 2"],
     "expected":{"formula":["x = 2"]}},
    {"id":"fraction","lines":["1","2"],
     "expected":{"formula":[r"\frac{1}{2}"]}},
    {"id":"table","lines":["Name      Count","Alpha      2","Beta      3"],
     "expected":{"table":[["Name","Count"],["Alpha","2"],["Beta","3"]]}},
    {"id":"chart","lines":["Loss","2","1","0","0 1 2","Epoch"],
     "expected":{"chart_labels":["Loss","2","1","0","0 1 2","Epoch"],
                 "chart_series":[[0,2],[1,1],[2,0]]}},
    {"id":"diagram","lines":["Client","Server"],
     "expected":{"diagram":[["Client","→","Server"]]}},
]


def draw_case(i):
    from PIL import Image,ImageDraw,ImageFont
    img=Image.new("RGB",(WIDTH,HEIGHT),"white")
    draw=ImageDraw.Draw(img)
    font=ImageFont.load_default()
    # Render at native resolution with enlarged bitmap labels to avoid
    # platform-specific fonts. Fixture text is deliberately ASCII.
    def text(x,y,value):
        layer=Image.new("RGB",(max(1,len(value)*12+12),24),"white")
        ImageDraw.Draw(layer).text((2,2),value,font=font,fill="black")
        layer=layer.resize((layer.width*2,layer.height*2),Image.Resampling.NEAREST)
        img.paste(layer,(x,y))
    draw.rectangle((0,0,31,31),fill=COLORS[i])
    case=CASES[i]
    if case["id"]=="fraction":
        text(290,65,"1")
        draw.line((280,120,350,120),fill="black",width=3)
        text(290,135,"2")
    elif case["id"]=="table":
        for y,(a,z) in enumerate(case["expected"]["table"]):
            text(45,55+y*75,a)
            text(350,55+y*75,z)
        for y in (50,125,200,275):
            draw.line((35,y,600,y),fill="black",width=2)
        for x in (35,330,600):
            draw.line((x,50,x,275),fill="black",width=2)
    elif case["id"]=="chart":
        draw.line((120,60,120,270,520,270),fill="black",width=3)
        draw.line((120,70,310,170,500,270),fill="blue",width=4)
        text(110,15,"Loss")
        for y,label in ((70,"2"),(170,"1"),(270,"0")):
            text(65,y-25,label)
            draw.line((110,y,120,y),fill="black",width=2)
        for x,label in ((120,"0"),(310,"1"),(500,"2")):
            draw.line((x,270,x,280),fill="black",width=2)
            text(x-12,282,label)
        text(285,318,"Epoch")
    elif case["id"]=="diagram":
        draw.rectangle((35,100,240,220),outline="black",width=3)
        draw.rectangle((395,100,600,220),outline="black",width=3)
        text(60,130,"Client")
        text(420,130,"Server")
        draw.line((240,160,395,160),fill="black",width=4)
        draw.polygon([(395,160),(375,150),(375,170)],fill="black")
    else:
        for n,line in enumerate(case["lines"]):
            text(40,55+n*65,line)
    return img


def generate(root):
    root=b.safe_root(root)
    s.need(not any(root.iterdir()),"AV_FIXTURE_EMPTY_ROOT_REQUIRED")
    ffmpeg=shutil.which("ffmpeg")
    s.need(ffmpeg is not None,"AV_FFMPEG_REQUIRED")
    # 2fps, 4 frames per state, 16s. No fabricated speech in a silent source.
    raw=b"".join(draw_case(i).tobytes()*4 for i in range(len(CASES)))
    path=b.safe_path(root,"fixture.mp4")
    subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-n","-f","rawvideo",
        "-pixel_format","rgb24","-video_size",f"{WIDTH}x{HEIGHT}","-framerate","2",
        "-i","pipe:0","-an","-c:v","libx264","-crf","0","-pix_fmt","yuv444p",str(path)],
        input=raw,capture_output=True,check=True,timeout=90)
    doc=s.resolve(root,local_media="fixture.mp4")
    duration=len(CASES)*STATE_MS
    s.need(doc["duration_ms"]==duration and doc["audio_status"]=="NO_AUDIO_STREAM",
           "AV_FIXTURE_MEDIA_INVALID")
    windows=[]
    for i,case in enumerate(CASES):
        # Read order is explicitly declared. Table lines are normalized only
        # for general text CER; exact cells are independently scored.
        text="\n".join(case["lines"])
        windows.append({"id":case["id"],"start_ms":i*STATE_MS,"end_ms":(i+1)*STATE_MS,
            "text":text,"marker_rgb":list(COLORS[i]),"expected":case["expected"]})
    gold={"schema":"av_gold_v1","corpus":"SYNTHETIC_RENDERED_V1",
          "source_sha256":doc["visual"]["sha256"],"duration_ms":duration,
          "windows":windows,"speech":[],"speech_applicability":"NO_AUDIO_STREAM"}
    b.write_once(root,Path("gold.json"),b.json_bytes(gold))
    return {"schema":"av_fixture_result_v1","source_sha256":gold["source_sha256"],
            "windows":len(windows),"duration_ms":duration,"gold_relative_path":"gold.json",
            "video_relative_path":"fixture.mp4","model_requests":0}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True)
    print(json.dumps(generate(p.parse_args(argv).root),sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
