import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from graphics_ocr import ocr_family


def fixture(output):
    (output / 'source.json').write_text('{"fixture":true}\n')
    surfaces = []
    for index in range(2):
        image = Image.new('RGB', (64, 32), (index * 100, 0, 0))
        relative = f'image-{index}.png'
        image.save(output / relative)
        surfaces.append({'asset_id': f'fixture.image.{index}', 'preview_path': relative,
                         'pixels_sha256': hashlib.sha256(image.tobytes()).hexdigest()})
    return [{'surfaces': surfaces}]


def response(args, **_):
    return SimpleNamespace(stdout=json.dumps({'path': args[1], 'candidates': [
        {'text': 'はい', 'confidence': 1.0, 'bbox': [0.1, 0.2, 0.6, 0.5]}]}) + '\n')


class OCRRecovery(unittest.TestCase):
    def test_interruption_keeps_first_batch_and_resume_runs_only_missing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            records = fixture(output)
            calls = []

            def interrupted(args, **kwargs):
                calls.append(args)
                if len(calls) == 2:
                    raise subprocess.TimeoutExpired(args, 60)
                return response(args, **kwargs)

            with patch('graphics_ocr.subprocess.run', side_effect=interrupted):
                with self.assertRaises(subprocess.TimeoutExpired):
                    ocr_family(output, 'fixture', records, Path('fixture-engine'), {'fixture': 1}, 1, False)
            checkpoint = json.loads((output / 'ocr-candidates.json').read_text())
            self.assertEqual(checkpoint['state'], 'in_progress')
            self.assertEqual(checkpoint['processed_surfaces'], 1)
            self.assertEqual(len(checkpoint['batches']), 1)
            with patch('graphics_ocr.subprocess.run', side_effect=response) as run:
                result = ocr_family(output, 'fixture', records, Path('fixture-engine'), {'fixture': 1}, 1, False)
                self.assertEqual(run.call_count, 1)
                self.assertTrue(run.call_args.args[0][1].endswith('fixture.image.1.png'))
            self.assertEqual(result['state'], 'complete')
            self.assertEqual(result['processed_surfaces'], 2)
            self.assertEqual(result['detections'], 2)
            checkpoint = json.loads((output / 'ocr-candidates.json').read_text())
            self.assertEqual(len(checkpoint['batches']), 2)

    def test_candidate_edit_is_rejected_against_saved_native_response(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            records = fixture(output)
            with patch('graphics_ocr.subprocess.run', side_effect=response):
                ocr_family(output, 'fixture', records, Path('fixture-engine'), {'fixture': 1}, 1, False)
            path = output / 'ocr-candidates.json'
            record = json.loads(path.read_text())
            record['samples'][0]['candidates'][0]['candidate_text'] = 'changed'
            path.write_text(json.dumps(record))
            with patch('graphics_ocr.subprocess.run') as run:
                with self.assertRaisesRegex(ValueError, 'native batch'):
                    ocr_family(output, 'fixture', records, Path('fixture-engine'), {'fixture': 1}, 1, False)
                run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
