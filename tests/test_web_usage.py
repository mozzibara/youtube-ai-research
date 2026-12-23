import json
import unittest
from datetime import datetime, timezone
from ytresearch.web import usage

NOW="2030-01-01T00:00:00+00:00"
RESET="2030-01-01T05:00:00Z"

def raw(fraction=.8):
    def bucket(window,reset=True):
        d={"window":window,"remaining_fraction":fraction}
        if reset: d["reset_time"]=RESET
        return d
    return {"status":"SUCCESS","num_turns":0,"conversation_id":"synthetic",
            "usage":{"input_tokens":0,"output_tokens":0,"total_tokens":0},
            "command":{"data":{"groups":[
                {"name":"Gemini Models","buckets":[bucket("5h"),bucket("weekly")]},
                {"name":"Claude and GPT models","buckets":[bucket("5h",False),bucket("weekly",False)]}]}}}

class UsageTests(unittest.TestCase):
    def test_observed_shape(self):
        q=usage.parse(json.dumps(raw()).encode(),NOW)
        self.assertEqual(len(q["buckets"]),4)
        self.assertIsNone(q["buckets"][-1]["reset_time"])
        self.assertNotIn("conversation_id",q)
        self.assertTrue(usage.permit(q,"Gemini Models",datetime.fromisoformat(NOW)))
        with self.assertRaises(ValueError):
            usage.permit(q,"Claude and GPT models",datetime.fromisoformat(NOW))

    def test_invalid_and_unknown(self):
        for fraction in (True,-.1,1.1,float("nan")):
            with self.assertRaises(ValueError):
                usage.parse(json.dumps(raw(fraction)).encode(),NOW)
        with self.assertRaises(ValueError):
            usage.parse(b'{"status":"SUCCESS","status":"SUCCESS"}',NOW)
        q=usage.parse(json.dumps(raw(0)).encode(),NOW)
        with self.assertRaises(ValueError):
            usage.permit(q,"Gemini Models",datetime.fromisoformat(NOW))
        q=usage.parse(json.dumps(raw()).encode(),NOW)
        with self.assertRaises(ValueError):
            usage.permit(q,"Gemini Models",datetime(2030,1,1,0,2,tzinfo=timezone.utc))

    def test_delta_unknown_and_reset(self):
        before=usage.parse(json.dumps(raw(.8)).encode(),NOW)
        after=usage.parse(json.dumps(raw(.7)).encode(),"2030-01-01T00:00:01Z")
        self.assertEqual(usage.compare(before,after),[])
        d=usage.compare(before,after,same_account_verified=True)
        self.assertAlmostEqual(d[0]["observed_delta_pp"],10)
        self.assertIsNone(d[-1]["observed_delta_pp"])
        after["buckets"][0]["reset_time"]="2030-01-01T06:00:00+00:00"
        self.assertIsNone(usage.compare(before,after,same_account_verified=True)[0]["observed_delta_pp"])
