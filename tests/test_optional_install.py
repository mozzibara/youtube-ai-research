import ast
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]

class OptionalInstallTests(unittest.TestCase):
    def test_default_has_no_optional_dependencies(self):
        base=(ROOT/"requirements-multimodal.txt").read_text()
        self.assertFalse(any(x in base.lower() for x in ("paddle","whisper","fastapi","uvicorn","jinja2")))
        web=(ROOT/"requirements-web.txt").read_text()
        self.assertNotIn("requirements-multimodal",web)
        self.assertNotIn("whisper",web)
        self.assertNotIn("paddle",web)

    def test_wrappers_static_and_embedded_python(self):
        script=(ROOT/"scripts/install-ytr.ps1").read_text()
        self.assertIn("[switch]$Web, [switch]$ASR, [switch]$OCR",script)
        self.assertIn("PLAN_ONLY_NO_INSTALL",script)
        self.assertIn("Read-Host",script)
        asr=(ROOT/"scripts/setup-asr.ps1").read_text()
        self.assertIn("3c1e4d471b94d2caed6e1a4ac847fd9649e348646106e9530f8aae730c3eae8b",asr)
        ocr=(ROOT/"scripts/setup-ocr.ps1").read_text()
        ast.parse(ocr.split("$Prepare=@'\\n".replace("\\n","\n"),1)[1].split("\n'@",1)[0])
        self.assertIn("--require-hashes",ocr)
        self.assertIn("--no-index",ocr)
        if shutil.which("pwsh"):
            # Parse scripts only; do not execute installers.
            cmd="$e=$null;$t=$null;[System.Management.Automation.Language.Parser]::ParseFile($args[0],[ref]$t,[ref]$e)|Out-Null;if($e.Count){exit 1}"
            for name in ("install-ytr.ps1","setup-asr.ps1","setup-ocr.ps1"):
                # No invocation of user scripts. Avoid host-specific CLI quoting.
                code=cmd.replace("$args[0]","'"+str(ROOT/"scripts"/name).replace("'","''")+"'")
                subprocess.run(["pwsh","-NoProfile","-NonInteractive","-Command",code],check=True,timeout=30)

    def test_vps_launcher_and_templates_static(self):
        import sys
        helper=ROOT/"scripts/ytr-vps-admin.py"
        code=helper.read_text(encoding="utf-8")
        tree=ast.parse(code)
        self.assertIn("CI_TREE_MISMATCH",code)
        self.assertIn("ACCEPTANCE_SLOT_ALREADY_ISSUED",code)
        self.assertIn("NO_INFERENCE_PREFLIGHT_VERIFIED",code)
        # Embedded reuse code compiles separately from its orchestration.
        embedded=next(n.value.value for n in ast.walk(tree) if isinstance(n,ast.Assign)
            and any(isinstance(t,ast.Name) and t.id=="reuse_code" for t in n.targets))
        ast.parse(embedded)
        caddy=(ROOT/"config/ytr.Caddyfile.example").read_text()
        self.assertIn("admin off",caddy)
        self.assertIn("reverse_proxy unix//run/ytr-web.sock",caddy)
        self.assertIn("header_up -Authorization",caddy)
        self.assertIn("header_up X-YTR-Proxy-Secret @PROXY_SECRET@",caddy)
        self.assertIn("request>headers delete",caddy)
        sock=(ROOT/"scripts/ytr-web.socket").read_text()
        self.assertIn("SocketMode=0660",sock)
        web=(ROOT/"scripts/ytr-web.service").read_text()
        self.assertIn("--fd 3 --no-proxy-headers",web)
        self.assertNotIn("--host 0.0.0.0",web)
        self.assertIn("EnvironmentFile=/etc/ytr/proxy.env",web)
        worker=(ROOT/"scripts/ytr-web-worker.service").read_text()
        self.assertNotIn("proxy.env",worker)
        if sys.platform=="linux":
            launcher=ROOT/"scripts/install-ytr-vps.sh"
            subprocess.run(["bash","-n",str(launcher)],check=True,timeout=10)
            p=subprocess.run(["bash",str(launcher),"--plan","--domain","ytr.example.com"],
                             capture_output=True,text=True,check=True,timeout=10)
            import json
            result=json.loads(p.stdout)
            self.assertEqual(result["mode"],"PLAN_ONLY")
            self.assertEqual(result["actual_operations"],0)
            self.assertFalse(result["live_execution_authorized"])
            for invalid in ("127.0.0.1","ytr.example.com/path","ytr.example.ts.net"):
                p=subprocess.run(["bash",str(launcher),"--plan","--domain",invalid],
                                 capture_output=True,timeout=10)
                self.assertNotEqual(p.returncode,0)

    def test_low_memory_vps_plan_and_bounded_production(self):
        import json
        import sys
        code=(ROOT/"scripts/ytr-vps-admin.py").read_text()
        ast.parse(code)
        self.assertIn("LOW_MEMORY_SWAP_OR_CGROUP_REQUIRED",code)
        self.assertIn("LOW_MEMORY_PREFLIGHT_REQUIRED",code)
        self.assertIn("values.update(max_attempts=1,max_duration_s=300,queue_limit=1)",code)
        self.assertIn("engine_pin,engine_tree=(a.web_pin,a.web_tree) if a.low_memory else (PIN,TREE)",code)
        if sys.platform=="linux":
            p=subprocess.run(["bash",str(ROOT/"scripts/install-ytr-vps.sh"),"--plan",
                              "--low-memory","--domain","ytr.example.com"],
                             capture_output=True,text=True,check=True,timeout=10)
            result=json.loads(p.stdout)
            self.assertEqual(result["runtime_profile"],"low_memory_v1")
            self.assertEqual(result["actual_operations"],0)
            self.assertFalse(result["live_execution_authorized"])
            self.assertIn("swap_bytes",result["resources"])
