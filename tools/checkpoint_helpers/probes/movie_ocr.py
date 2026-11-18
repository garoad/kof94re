from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,json,hashlib
root=Path(__file__).resolve().parents[1]
for family in ['MOVIE','OPENING','OROCHI','NESTS']:
 p=root/'probes/media-review'/family
 images=sorted((p/'frames').glob('*.png'))
 groups=[images[n::4] for n in range(4)]
 with ThreadPoolExecutor(4) as pool:
  results=list(pool.map(lambda paths:subprocess.run([str(root/'probes/vision_ocr'),*(str(p) for p in paths)],capture_output=True,text=True,check=True),groups))
 rows=[json.loads(line) for r in results for line in r.stdout.splitlines()]
 rows.sort(key=lambda r:r['path'])
 report={'purpose':'OCR-candidates-only; no adoption or completeness implied','tool':'macOS Vision VNRecognizeTextRequest accurate ja-JP en-US; language correction disabled','images':len(images),'errors':sum('error' in r for r in rows),'records':rows}
 (p/'ocr-candidates.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(family,len(rows),report['errors'],flush=True)
