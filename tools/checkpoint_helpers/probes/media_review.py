from pathlib import Path
import av
import hashlib
import json
import math
import sys
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'probes/media-review'
OUT.mkdir(exist_ok=True)

def survey(name):
    source = ROOT / 'extracted/ADX' / (name+'.AFS')
    dest = OUT / name
    dest.mkdir(exist_ok=True)
    frames_dir = dest / 'frames'
    frames_dir.mkdir(exist_ok=True)
    checksum = hashlib.sha256()
    frame_records = []
    selected = []
    next_time = 0
    with av.open(str(source)) as container:
        streams = [{'index':s.index,'type':s.type,'codec':s.codec_context.name,
                    'id':s.id,'time_base':str(s.time_base),'duration':s.duration}
                   for s in container.streams]
        video = container.streams.video[0]
        fps = str(video.average_rate)
        for i, frame in enumerate(container.decode(video=0)):
            im = frame.to_image()
            raw = im.tobytes()
            checksum.update(raw)
            stamp = float(frame.pts * frame.time_base)
            h = hashlib.sha256(raw).hexdigest()
            frame_records.append({'index':i,'pts':frame.pts,'time_base':str(frame.time_base),
                                  'rgb_sha256':h,'key_frame':frame.key_frame})
            if stamp >= next_time:
                filename = f'{i:06d}.png'
                im.save(frames_dir / filename)
                selected.append({'index':i,'seconds':stamp,'image':filename,'sha256':h})
                next_time = math.floor(stamp)+1
    cols, count = 5, 30
    tw, th = 258, 208
    for page in range(math.ceil(len(selected)/count)):
        chosen = selected[page*count:page*count+count]
        canvas = Image.new('RGB',(cols*tw,math.ceil(len(chosen)/cols)*th),(25,25,25))
        draw = ImageDraw.Draw(canvas)
        for i,record in enumerate(chosen):
            im = Image.open(frames_dir/record['image'])
            im.thumbnail((tw-4,th-28))
            x=(i%cols)*tw; y=(i//cols)*th
            draw.text((x+3,y+3),f"{name} {record['seconds']:.2f}s #{record['index']}",fill='white')
            canvas.paste(im,(x+2,y+23))
        canvas.save(dest/f'contact-{page:02d}.png')
    report = {'purpose':'candidate-video-content-survey','iso_path':'/ADX/'+name+'.AFS;1',
              'av_version':av.__version__,'format':container.format.name,'streams':streams,
              'fps':fps,'width':frame.width,'height':frame.height,'frame_count':len(frame_records),
              'last_frame_seconds':stamp,'aggregate_rgb_sha256':checksum.hexdigest(),
              'stored_sha256':hashlib.file_digest(source.open('rb'),'sha256').hexdigest(),
              'all_frames':frame_records,'samples':selected,
              'contact_sheet_count':math.ceil(len(selected)/count)}
    (dest/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('all_frames','samples')}) ,flush=True)

for name in sys.argv[1:] or ['MOVIE','OPENING','OROCHI','NESTS']:
    survey(name)
