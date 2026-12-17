"""R01 native region candidates; actual pixels, mocked OCR in standard CI."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ytresearch import av_fixture as f, av_specialist as s, av_extract as e


class SpecialistTests(unittest.TestCase):
    def test_fraction_regions_and_raw_evidence(self):
        image=f.draw_case(4)
        outputs=iter([("1",b"raw numerator"),("2",b"raw denominator")])
        result=s.analyze(image,lambda crop:next(outputs))
        item=result["candidate"]
        self.assertEqual(item["latex_candidate"],r"\frac{1}{2}")
        self.assertFalse(item["layout_verified"])
        for part in item["parts"]:
            x,y,w,h=part["bbox"]
            self.assertEqual(part["crop_rgb_sha256"],
                             hashlib.sha256(image.crop((x,y,x+w,y+h)).tobytes()).hexdigest())
            self.assertEqual(part["raw_tsv_sha256"],
                             hashlib.sha256(part["raw_tsv"].encode()).hexdigest())

    def test_ruled_table_pixel_grid_and_missing_cell(self):
        image=f.draw_case(5)
        values=iter(["Name","Count","Alpha","","Beta","3"])
        result=s.analyze(image,lambda crop:(next(values),b"mock raw"))["candidate"]
        self.assertEqual(result["kind"],"RULED_TABLE")
        self.assertEqual([[cell["text"] for cell in row] for row in result["rows"]],
                         [["Name","Count"],["Alpha",""],["Beta","3"]])
        self.assertTrue(result["rows"][1][1]["uncertain"])
        self.assertEqual((result["rows"][2][1]["row"],result["rows"][2][1]["column"]),(2,1))
        self.assertIsNone(result["column_spans"])

    def test_unsupported_screens_do_not_invoke_region_ocr(self):
        def unexpected(crop):
            self.fail("unsupported geometry must not trigger OCR")
        for i in (0,1,2,3,6,7):
            self.assertIsNone(s.analyze(f.draw_case(i),unexpected)["candidate"])

    def test_fraction_abstains_on_unrecognized_term(self):
        values=iter(["1",""])
        result=s.analyze(f.draw_case(4),lambda crop:(next(values),b"mock raw"))
        self.assertIsNone(result["candidate"]["latex_candidate"])

    def test_region_adapter_uses_explicit_psm_and_actual_source_hash(self):
        header=("level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n")
        def raw(text):
            return (header+"5\t1\t1\t1\t1\t1\t12\t12\t8\t12\t95\t"+text+"\n").encode()
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"source.png"
            f.draw_case(4).save(path)
            with patch.object(e,"tesseract",side_effect=[raw("1"),raw("2")]) as reader:
                result=s.inspect_frame(path)
            self.assertEqual(result["source_sha256"],hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(result["candidate"]["latex_candidate"],r"\frac{1}{2}")
            self.assertEqual(reader.call_count,2)
            self.assertTrue(all(call.kwargs=={"language":"eng","psm":7} for call in reader.call_args_list))
            self.assertFalse(result["engine_selection_verified"])


class PaddleProjectionTests(unittest.TestCase):
    @staticmethod
    def raw(blocks, size=(1280,720), words=()):
        return {"width":size[0],"height":size[1],
                "model_settings":{"use_doc_preprocessor":False,"use_seal_recognition":False,"use_chart_recognition":False},
                "parsing_res_list":[{"block_label":k,"block_content":t,"block_bbox":b,"block_order":i} for i,(k,t,b) in enumerate(blocks)],
                "overall_ocr_res":{"rec_texts":[t for t,b in words],"rec_boxes":[b for t,b in words],"rec_scores":[0.9]*len(words)}}

    def test_actual_code_geometry_and_scroll_candidate(self):
        from PIL import Image
        image=Image.new("RGB",(1280,720),"white")
        first=self.raw([("text","def total(items):",[64,67,367,97]),
                        ("text","value = θ",[134,138,300,164]),
                        ("text","for x in items:",[134,208,401,234]),
                        ("text","value += x ",[205,279,388,304])])
        a=s.project_paddle(first,image)
        self.assertEqual([x["visible_line"] for x in a["code"]],["def total(items):","    value = θ","    for x in items:","        value += x"])
        self.assertEqual(a["slide"],[])
        z=self.raw([("text","for x in items:",[134,68,401,95]),
                    ("text","value += x ",[206,139,388,165]),
                    ("text","return value ",[136,209,351,235])])
        self.assertEqual([x["visible_line"] for x in s.project_paddle(z,image,a)["code"]],
                         ["    for x in items:","        value += x","    return value"])
        self.assertIsNone(s.project_paddle(z,image)["code"][0]["visible_line"])

    def test_slide_revision_and_terminal_not_slide(self):
        from PIL import Image
        im=Image.new("RGB",(1280,720),"white")
        rows=[("text","Network basics ",[67,70,285,103]),("text","Request",[67,183,304,213])]
        a=s.project_paddle(self.raw(rows),im)
        b=s.project_paddle(self.raw(rows+[("text","Status 201",[68,290,250,323])]),im,a)
        self.assertEqual(a["slide"][0]["raw_text"],"Network basics ")
        self.assertEqual(a["slide"][0]["text"],"Network basics")
        self.assertTrue(b["revision_candidate"])
        t=s.project_paddle(self.raw([("text","PS> python demo. py ",[65,69,386,99]),("text","Result: 12",[65,139,245,164])]),im)
        self.assertEqual([x["role"] for x in t["terminal"]],["command_candidate","output_candidate"])
        self.assertEqual(t["slide"],[])

    def test_formula_preserves_matrix_error_and_splits_explicit_separator(self):
        self.assertEqual(s.formula_parts(r"\frac{3}{7}\quad x^{2}=9"),[r"\frac{3}{7}","x^{2}=9"])
        matrix=r"\left[\begin{array}{l l l l}{1}&{0}&{}\\ {0}&{1}&{}\end{array}\right]"
        self.assertEqual(s.formula_parts(matrix),[matrix])
        nested=r"\frac{a\quad b}{c}"
        self.assertEqual(s.formula_parts(nested),[nested])

    def test_table_span_and_cell_geometry(self):
        row={"pred_html":'<table><tr><td colspan="2">Header</td></tr><tr><td>ltem</td><td>2</td></tr></table>',
             "cell_box_list":[[0,0,100,20],[0,20,50,40],[50,20,100,40]]}
        cells=s.table_projection(row,(100,40))
        self.assertEqual([(x["row"],x["column"],x["colspan"],x["text"]) for x in cells],[(0,0,2,"Header"),(1,0,1,"ltem"),(1,1,1,"2")])
        with self.assertRaisesRegex(ValueError,"AV_TABLE_BOX_COUNT"):
            s.table_projection({**row,"cell_box_list":[]},(100,40))

    def test_diagram_requires_visible_arrowhead(self):
        from PIL import Image,ImageDraw
        im=Image.new("RGB",(1280,720),"white");d=ImageDraw.Draw(im)
        d.rectangle((80,170,450,340),outline="black",width=4)
        d.rectangle((810,170,1180,340),outline="black",width=4)
        d.line((450,255,810,255),fill="black",width=4)
        labels=[{"text":"Client","bbox":[134,221,101,43]},{"text":"Server","bbox":[872,222,113,43]}]
        self.assertEqual(s.diagram_geometry(im,labels,[78,167,1101,173]),[])
        d.polygon([(780,240),(810,255),(780,270)],fill="black")
        links=s.diagram_geometry(im,labels,[78,167,1101,173])
        self.assertEqual([(x["from"],x["to"]) for x in links],[("Client","Server")])

    def test_chart_visible_linear_and_log_candidates(self):
        from PIL import Image,ImageDraw
        im=Image.new("RGB",(1280,720),"white");d=ImageDraw.Draw(im);labels=[]
        for x,vals in [(120,["2","1","0"]),(760,["100","10","1"])]:
            d.line((x,120,x,540,x+450,540),fill="black",width=3)
            for y,t in zip((140,340,540),vals):
                d.line((x-10,y,x,y),fill="black",width=2)
                labels.append({"text":t,"bbox":[x-100,y-20,40,32]})
            d.line((x,540,x+420,140),fill="blue",width=3)
            for j in range(3):
                labels.append({"text":str(j),"bbox":[x+210*j-10,555,20,27]})
        plots=s.chart_geometry(im,labels,[0,0,1280,720])
        self.assertEqual([p["scale"] for p in plots],["linear","log10"])
        self.assertTrue(all(len(p["series"])==3 for p in plots))

    def test_reject_wrong_dimensions_and_nonlocal_settings(self):
        from PIL import Image
        im=Image.new("RGB",(100,100),"white")
        raw=self.raw([],size=im.size)
        with self.assertRaisesRegex(ValueError,"AV_PADDLE_FRAME_SIZE"):
            s.project_paddle({**raw,"height":1},im)
        raw["model_settings"]["use_chart_recognition"]=True
        with self.assertRaisesRegex(ValueError,"AV_PADDLE_SETTINGS"):
            s.project_paddle(raw,im)


class PaddleFirewallContractTests(unittest.TestCase):
    def test_legacy_identity_and_versioned_firewall_identity(self):
        import os
        with patch.dict(os.environ, clear=True):
            local=s.paddle_identity()
            old=s.paddle_identity(s.PADDLE_PHYSICAL_POLICY)
            self.assertEqual(s.runtime_paddle_identity(),local)
            self.assertEqual(local["network_policy"],"LOCAL_PINNED_MODELS_V1")
            self.assertEqual(old["network_policy"],"PHYSICAL_ISOLATION_SAMPLED_V4")
            self.assertNotEqual(old,local)
            self.assertTrue(s.valid_paddle_identity(local))
            with patch.dict(os.environ,{s.PADDLE_POLICY_ENV:s.PADDLE_PHYSICAL_POLICY}):
                self.assertEqual(s.runtime_paddle_identity(),old)
            with patch.dict(os.environ,{s.PADDLE_FIREWALL_ENV:"a"*32}):
                new=s.runtime_paddle_identity()
                self.assertNotEqual(old,new)
                self.assertEqual(new["network_policy"],"HOST_FIREWALL_DENY_ALL_SAMPLED_V1")
                self.assertTrue(s.valid_paddle_identity(old))
                self.assertTrue(s.valid_paddle_identity(new))
                self.assertFalse(s.valid_paddle_identity({**new,"network_policy":"UNKNOWN"}))
                self.assertEqual(s.paddle_identity(),local)
            with patch.dict(os.environ,{s.PADDLE_FIREWALL_ENV:";not a token"}):
                with self.assertRaisesRegex(ValueError,"AV_PADDLE_FIREWALL_TOKEN"):
                    s.offline_gate()

    def test_connected_default_and_explicit_policy_fail_closed(self):
        import os, subprocess
        with patch.dict(os.environ, clear=True), patch("subprocess.run") as run:
            s.offline_gate()
            run.assert_not_called()
            with patch.dict(os.environ,{s.PADDLE_POLICY_ENV:s.PADDLE_LOCAL_POLICY}):
                s.offline_gate()
                run.assert_not_called()
            for env,code in (
                ({s.PADDLE_POLICY_ENV:"UNKNOWN"},"AV_PADDLE_NETWORK_POLICY"),
                ({s.PADDLE_POLICY_ENV:""},"AV_PADDLE_NETWORK_POLICY"),
                ({s.PADDLE_POLICY_ENV:s.PADDLE_FIREWALL_POLICY},"AV_PADDLE_NETWORK_POLICY_CONFLICT"),
                ({s.PADDLE_POLICY_ENV:s.PADDLE_LOCAL_POLICY,s.PADDLE_FIREWALL_ENV:"a"*32},"AV_PADDLE_NETWORK_POLICY_CONFLICT"),
                ({s.PADDLE_POLICY_ENV:s.PADDLE_PHYSICAL_POLICY,s.PADDLE_FIREWALL_ENV:"a"*32},"AV_PADDLE_NETWORK_POLICY_CONFLICT"),
            ):
                with patch.dict(os.environ,env,clear=True):
                    with self.assertRaisesRegex(ValueError,"^"+code+"$"):
                        s.offline_gate()
            run.assert_not_called()
            with patch.dict(os.environ,{s.PADDLE_POLICY_ENV:s.PADDLE_PHYSICAL_POLICY}), patch("os.name","nt"):
                run.return_value=subprocess.CompletedProcess([],2,b"",b"")
                with self.assertRaisesRegex(ValueError,"AV_PADDLE_NETWORK_NOT_ISOLATED"):
                    s.offline_gate()
                run.return_value=subprocess.CompletedProcess([],0,b"ISOLATED\n",b"")
                s.offline_gate()

    def test_firewall_token_does_not_bypass_gate(self):
        import os, subprocess, base64
        from unittest.mock import MagicMock
        # Only synthetic PowerShell results here; never alter host firewall.
        with patch.dict(os.environ,{s.PADDLE_FIREWALL_ENV:"b"*32}), patch("os.name","nt"), patch("ytresearch.av_specialist.Path", return_value=MagicMock(__truediv__=MagicMock(return_value="powershell.exe"))), patch("subprocess.run") as run:
            run.return_value=subprocess.CompletedProcess([],0,b"FIREWALL_DENY_ALL_ACTIVE\n",b"")
            s.offline_gate()
            script=base64.b64decode(run.call_args.args[0][-1]).decode("utf-16-le")
            for required in ("ActiveStore","Get-NetFirewallProfile","Get-NetFirewallSecurityFilter",
                             "EnforcementStatus","OverrideBlockRules","Get-NetFirewallApplicationFilter",
                             "Get-NetFirewallInterfaceFilter","Get-NetFirewallPortFilter","Inbound","Outbound"):
                self.assertIn(required,script)
            self.assertNotIn("New-NetFirewallRule",script)
            self.assertIn("$ErrorActionPreference='Stop'",script)
            self.assertIn("$ProgressPreference='SilentlyContinue'",script)
            self.assertLess(script.index("$ProgressPreference="),script.index("Get-Service"))
            self.assertNotIn("$WarningPreference",script)
            for rc,out,err,reason in (
                (1,b"",b"","EXIT"),
                (2,b"FIREWALL_DENY_ALL_ACTIVE",b"","EXIT"),
                (0,b"ISOLATED",b"","MARKER"),
                (0,b"FIREWALL_DENY_ALL_ACTIVE",b"error","STDERR"),
                (0,b"FIREWALL_DENY_ALL_ACTIVE",b"#< CLIXML\\r\\n<Objs />","STDERR"),
            ):
                run.return_value=subprocess.CompletedProcess([],rc,out,err)
                with self.assertRaisesRegex(ValueError,"^AV_PADDLE_FIREWALL_UNVERIFIED_"+reason+"$"):
                    s.offline_gate()
            run.side_effect=subprocess.TimeoutExpired("powershell",40)
            with self.assertRaisesRegex(ValueError,"^AV_PADDLE_FIREWALL_UNVERIFIED_TIMEOUT$"):
                s.offline_gate()
            run.side_effect=OSError("synthetic launch failure")
            with self.assertRaisesRegex(ValueError,"^AV_PADDLE_FIREWALL_UNVERIFIED_LAUNCH$"):
                s.offline_gate()


class PaddleLoadingLifecycleTests(unittest.TestCase):
    def run_worker_case(self, case, expected=None, *, profile=s.PADDLE_LEGACY_PROFILE):
        # Exact version-specific lifecycle, synthetic models only. No Paddle imports,
        # model weights, network or user environment are used by standard CI.
        import importlib.metadata, io, json, os, sys
        from types import SimpleNamespace
        lazy='PP-LCNet_x1_0_doc_ori'
        eager=s.PADDLE_MODELS-{lazy}
        self.assertEqual(len(eager),10)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve();exchange=root/'exchange';exchange.mkdir()
            (root/'requirements.lock').write_text('',encoding='ascii')
            (root/'effective-pipeline-v4.yaml').write_text('synthetic',encoding='ascii')
            models={n:{'model_name':n,'model_dir':'placeholder'} for n in s.PADDLE_MODELS}
            for name in models:(root/'models'/name).mkdir(parents=True)
            cfg={'use_chart_recognition':False,'models':models}
            frame=root/'frame.png';frame.write_bytes(b'synthetic frame')
            count=2 if case=='table' else 1
            request=json.dumps({'frame':str(frame),'sha256':s.file_digest(frame)})+'\n'
            created=[];predictions=[]
            class BasePipeline:
                def create_model(self,config,**kwargs):
                    created.append(config['model_name']);return object()
            class _LayoutParsingPipelineV2(BasePipeline):
                use_chart_recognition=False
            class _TableRecognitionPipelineV2(BasePipeline):pass
            class Manager:
                def __getitem__(self,name):raise AssertionError('unprotected lookup')
            manager=Manager()
            original=BasePipeline.create_model;lookup=Manager.__getitem__
            class Result(dict):
                def save_to_json(self,path):Path(path).write_text(json.dumps(self),encoding='ascii')
            test=self
            class Pipeline:
                def __init__(self,**kwargs):
                    self.layout=_LayoutParsingPipelineV2();self.table=_TableRecognitionPipelineV2()
                    for name in sorted(eager):
                        if case=='missing_eager' and name=='PP-DocBlockLayout':continue
                        self.layout.create_model(models[name])
                    if case!='missing_chart':
                        self.layout.create_model({'model_name':'PP-Chart2Table','model_dir':None})
                def predict(self,path,**kwargs):
                    test.assertTrue((exchange/'ready').is_file())
                    test.assertIs(kwargs['use_table_orientation_classify'],True)
                    if profile == s.PADDLE_MAX640_PROFILE:
                        test.assertEqual(kwargs['text_det_limit_side_len'],640)
                        test.assertEqual(kwargs['text_det_limit_type'],'max')
                    else:
                        test.assertNotIn('text_det_limit_side_len',kwargs)
                        test.assertNotIn('text_det_limit_type',kwargs)
                    test.assertEqual((exchange/'ready').read_text(encoding='ascii'),s.paddle_ready_marker(profile))
                    predictions.append(path)
                    if case=='fallback':manager[lazy]
                    if case=='bad_owner':self.layout.create_model(models[lazy])
                    if case=='bad_dir':self.table.create_model({**models[lazy],'model_dir':str(root/'wrong')})
                    if case=='remote':self.table.create_model({**models[lazy],'genai_config':{'api':'forbidden'}})
                    if case=='unknown':self.table.create_model({'model_name':'not-pinned','model_dir':str(root/'wrong')})
                    if case=='table' and len(predictions)==2:
                        self.table.create_model(models[lazy])
                        # PaddleX may also lazily construct a second OCR subpipeline.
                        for name in ('PP-OCRv5_server_det','korean_PP-OCRv5_mobile_rec'):
                            self.table.create_model(models[name])
                    table=(case=='missing_lazy' or (case=='table' and len(predictions)==2))
                    return [Result(table_res_list=[{}] if table else [])]
                def close(self):pass
            modules={'yaml':SimpleNamespace(safe_load=lambda _:cfg),
                     'paddleocr':SimpleNamespace(PPStructureV3=Pipeline),
                     'paddlex.inference.pipelines.base':SimpleNamespace(BasePipeline=BasePipeline),
                     'paddlex.inference.utils.official_models':SimpleNamespace(official_models=manager)}
            with patch.dict(sys.modules,modules),patch.dict(os.environ,clear=True), \
                 patch.object(sys,'version_info',(3,12,10)),patch('platform.machine',return_value='AMD64'), \
                 patch.object(sys,'stdin',io.StringIO(request*count)),patch.object(s,'offline_gate'), \
                 patch.object(s,'check_prepared',return_value=Path(sys.executable)) as assets:
                if expected:
                    with self.assertRaises(ValueError) as caught:
                        s.selected_worker(root,exchange,profile=profile)
                    self.assertEqual(str(caught.exception),expected)
                else:
                    s.selected_worker(root,exchange,profile=profile)
                    self.assertEqual(assets.call_count,2)
                    self.assertTrue(all(c.kwargs=={'full':True} for c in assets.call_args_list))
            self.assertIs(BasePipeline.create_model,original)
            self.assertIs(Manager.__getitem__,lookup)
            self.assertEqual(len(list(exchange.glob('*.done'))),0 if expected else count)
            self.assertEqual((exchange/'ready').is_file(),case not in ('missing_eager','missing_chart'))
            if expected:self.assertNotIn(lazy,created)
            return created,predictions

    def test_max640_worker_explicit_overrides_and_lazy_table(self):
        created,predictions=self.run_worker_case('table',profile=s.PADDLE_MAX640_PROFILE)
        self.assertEqual(set(created),s.PADDLE_MODELS)
        self.assertEqual(len(predictions),2)

    def test_max640_identity_and_unknown_profile_rejected(self):
        for policy in (s.PADDLE_LOCAL_POLICY,s.PADDLE_PHYSICAL_POLICY,s.PADDLE_FIREWALL_POLICY):
            legacy=s.paddle_identity(policy)
            self.assertNotIn("inference_profile",legacy)
            self.assertEqual(s.paddle_profile(legacy),s.PADDLE_LEGACY_PROFILE)
            repaired=s.paddle_identity(policy,profile=s.PADDLE_MAX640_PROFILE)
            self.assertEqual(repaired,{**legacy,"inference_profile":"TEXT_DET_MAX640_V1",
                         "predict_overrides":{"text_det_limit_side_len":640,"text_det_limit_type":"max"}})
            self.assertTrue(s.valid_paddle_identity(repaired))
            self.assertEqual(s.paddle_profile(repaired),s.PADDLE_MAX640_PROFILE)
            self.assertFalse(s.valid_paddle_identity({**repaired,"predict_overrides":{"text_det_limit_side_len":736,"text_det_limit_type":"min"}}))
            self.assertFalse(s.valid_paddle_identity({**repaired,"predict_overrides":{"text_det_limit_side_len":640.0,"text_det_limit_type":"max"}}))
            with self.assertRaisesRegex(ValueError,"AV_PADDLE_INFERENCE_PROFILE"):
                s.paddle_profile({**legacy,"inference_profile":"TEXT_DET_MAX640_V1"})
        with self.assertRaisesRegex(ValueError,"AV_PADDLE_INFERENCE_PROFILE"):
            s.PaddleWorker(".",profile="UNKNOWN")
        with self.assertRaisesRegex(ValueError,"AV_PADDLE_INFERENCE_PROFILE"):
            s.selected_worker(".",".",profile="UNKNOWN")

    def test_worker_launch_argv_and_ready_profile_mismatch(self):
        import subprocess, sys
        for profile,marker,accepted in (
            (s.PADDLE_LEGACY_PROFILE,"READY",True),
            (s.PADDLE_MAX640_PROFILE,"READY:TEXT_DET_MAX640_V1",True),
            (s.PADDLE_MAX640_PROFILE,"READY",False),
        ):
            worker=s.PaddleWorker(".",profile=profile)
            with patch.object(s,"offline_gate"),patch.object(s,"check_prepared",return_value=Path(sys.executable)), \
                 patch("subprocess.Popen") as popen,patch.object(worker,"close") as close, \
                 patch.object(worker,"wait",side_effect=lambda path,timeout:path.write_text(marker,encoding="ascii")):
                try:
                    if accepted:
                        self.assertIs(worker.__enter__(),worker)
                        close.assert_not_called()
                    else:
                        with self.assertRaisesRegex(ValueError,"AV_PADDLE_WORKER_PROFILE_MISMATCH"):
                            worker.__enter__()
                        close.assert_called_once_with(abort=True)
                    popen.assert_called_once()
                    args=popen.call_args.args[0]
                    self.assertEqual(args[1:3],["-I","-B"])
                    self.assertEqual(args[4],"--local-paddle-worker")
                    self.assertEqual(args[7:],[profile] if profile==s.PADDLE_MAX640_PROFILE else [])
                finally:
                    worker.log.close()
                    worker.temp.cleanup()

    def test_lecture_needs_no_unused_lazy_model(self):
        created,predictions=self.run_worker_case('lecture')
        self.assertEqual(set(created),s.PADDLE_MODELS-{'PP-LCNet_x1_0_doc_ori'})
        self.assertEqual(len(predictions),1)

    def test_table_late_initialization_and_repeated_ocr(self):
        created,predictions=self.run_worker_case('table')
        self.assertEqual(set(created),s.PADDLE_MODELS)
        self.assertEqual(len(created),13)
        self.assertEqual(len(predictions),2)

    def test_missing_required_models_or_chart_rejected(self):
        for case in ('missing_eager','missing_chart','missing_lazy'):
            with self.subTest(case=case):self.run_worker_case(case,'AV_PADDLE_LOADED_MODELS')

    def test_deferred_model_guard_remains_fail_closed(self):
        for case in ('bad_owner','bad_dir','remote','unknown','fallback'):
            with self.subTest(case=case):
                self.run_worker_case(case,'AV_PADDLE_FALLBACK_BLOCKED' if case=='fallback' else 'AV_PADDLE_UNBOUND_MODEL')


class PaddleReviewProjectionTests(unittest.TestCase):
    @staticmethod
    def word(text,x,y,w=20,h=20):
        return {'text':text,'bbox':[x,y,w,h],'confidence':.9}

    def test_rows_preserve_glyphs_and_words(self):
        a=[self.word('B',70,12),self.word('A',10,10),self.word('C',10,60)]
        rows,maths,missing=s.screen_rows_review(a,[])
        self.assertEqual([r['text'] for r in rows],['A B','C'])
        self.assertEqual(rows[0]['words'],[a[1],a[0]])
        self.assertFalse(rows[0]['reading_order_verified'])
        self.assertEqual(maths,[]);self.assertEqual(missing,[])

    def test_formula_latex_not_literal_and_no_fake_text(self):
        a=self.word(r'\frac{3}{7}',10,10,60,60);b=self.word('value',10,100)
        region={'bbox':[10,10,60,60],'raw_text':a['text']}
        rows,maths,missing=s.screen_rows_review([a,b],[region])
        self.assertEqual([r['text'] for r in rows],['value'])
        self.assertIsNone(maths[0]['literal_text']);self.assertEqual(len(missing),1)
        a=self.word(r'\frac{3}{7}',100,100)
        rows,maths,missing=s.screen_rows_review([a],[region])
        self.assertEqual(rows[0]['text'],a['text'])
        self.assertEqual(maths,[]);self.assertEqual(len(missing),1)

    def plot(self,explicit=False):
        from PIL import Image,ImageDraw
        im=Image.new('RGB',(400,400),'white');d=ImageDraw.Draw(im)
        d.line((60,30,60,300),fill='black',width=3)
        d.line((60,300,350,300),fill='black',width=3)
        xt=[self.word(str(i),60+i*120-3,320,20,20) for i in range(3)]
        yt=[self.word(str(i),20,290-i*120,20,20) for i in (2,1,0)]
        for i in range(3):
            d.line((50,300-i*120,60,300-i*120),fill='black',width=3)
            if explicit:d.line((60+i*120,300,60+i*120,311),fill='black',width=3)
        d.line((60,300,300,60),fill='blue',width=3)
        p={'bbox':[59,30,292,270],'scale':'linear','x_ticks':xt,'y_ticks':yt,
           'series':[{'x_label':float(i),'pixel_tolerance':10,'pixel':[67+120*i,293-120*i],
                      'y_estimate':i,'y_interval':[i-.1,i+.1]} for i in range(3)],
           'x_fit':[1/120,-67/120],'y_fit':[-1/120,2.5]}
        return im,p

    def test_visible_ticks_and_origin_candidate(self):
        im,p=self.plot(True);out=s.review_chart_calibration(im,p)
        self.assertEqual(out['calibration_review'],'VISIBLE_X_AND_Y_TICKS')
        self.assertEqual(out['x_anchor_pixels'],[60,180,300])
        self.assertFalse(out['spatial_assignment_verified'])
        im,p=self.plot();out=s.review_chart_calibration(im,p)
        self.assertEqual(out['calibration_review'],'ORIGIN_ALIGNED_X_LABEL_CANDIDATE')
        self.assertEqual(out['x_anchor_pixels'],[60,180,300])
        self.assertEqual(out['axis_origin_pixel'],[60,300])

    def test_partial_ticks_and_missing_trace_abstain(self):
        from PIL import ImageDraw
        im,p=self.plot();ImageDraw.Draw(im).line((180,300,180,311),fill='black',width=3)
        out=s.review_chart_calibration(im,p)
        self.assertEqual(out['calibration_review'],'RETAINED_V1_UNRESOLVED')
        self.assertEqual(out['series'],p['series'])
        im,p=self.plot();ImageDraw.Draw(im).rectangle((170,40,190,280),fill='white')
        self.assertEqual(s.review_chart_calibration(im,p)['calibration_review'],'RETAINED_V1_UNRESOLVED')

    def test_reproject_preserves_source(self):
        import copy
        im,p=self.plot()
        old={'schema':s.PADDLE_PROJECTION,'screen_lines':[self.word('a',10,10)],
             'formula':[],'chart':[{'plots':[p]}],'code':[{'visible_line':'    x = theta'}]}
        before=copy.deepcopy(old);out=s.reproject_paddle_review_v2(old,im)
        self.assertEqual(old,before);self.assertEqual(out['code'],old['code'])
        self.assertEqual(out['schema'],s.PADDLE_REVIEW_PROJECTION)
        self.assertNotEqual(out['chart'],old['chart'])
        self.assertEqual(out['screen_observations'],old['screen_lines'])


if __name__=="__main__":
    unittest.main()
