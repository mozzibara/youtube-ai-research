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


if __name__=="__main__":
    unittest.main()
