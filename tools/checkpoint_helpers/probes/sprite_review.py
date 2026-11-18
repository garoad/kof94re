from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from grc import decompress
from PIL import Image,ImageDraw
import hashlib,json,math,struct
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'probes/sprite-review'
OUT.mkdir(exist_ok=True)

def word(data,offset):
    return struct.unpack_from('<I',data,offset)[0]

def compose(raw,width,height,mask,original):
    im=Image.new('L',(width*32,height*32))
    mbytes=math.ceil(height/8)
    at=0
    for x in range(width):
        bits=int.from_bytes(mask[x*mbytes:(x+1)*mbytes],'little')
        for y in range(height):
            if bits & (1<<(mbytes*8-1-y)):
                payload=raw[at:at+512];at+=512
                pixels=bytes(v*17 for b in payload for v in (b&15,b>>4))
                tile=Image.frombytes('L',(32,32),pixels)
                if original:
                    tile=tile.crop((0,0,16,16)).resize((32,32),Image.Resampling.NEAREST)
                im.paste(tile,(x*32,y*32))
    return im

def survey(path):
    d=path.read_bytes()
    name=str(path.relative_to(ROOT/'extracted')).replace('/','__')
    folder=OUT/name
    folder.mkdir(exist_ok=True)
    if path.suffix=='.CNV':
        bases=[0];end=len(d)
    else:
        count=word(d,0)//4
        bases=[word(d,i*4) for i in range(count)]
        if bases[-1]==len(d):bases.pop()
    records=[];errors=[];refs=[];images=[];seen=set();groups=[]
    original=path.stem in ('TITLE','GAME','EDEMO','TDEMO','PSEL') or path.parent.name in ('PL2','PL3')
    for gi,base in enumerate(bases):
        end=bases[gi+1] if gi+1<len(bases) else len(d)
        first=word(d,base)&0x7fffffff
        if first%4 or not 4<=first<=end-base:
            errors.append({'group':gi,'base':base,'first':first,'reason':'Invalid table header'});continue
        n=first//4;groups.append({'index':gi,'base':base,'end':end,'reference_count':n})
        for index in range(n):
            entry=word(d,base+index*4)
            at=base+(entry&0x7fffffff)
            refs.append({'group':gi,'index':index,'offset':at,'word':entry,'fallback':bool(entry&0x80000000)})
            if at in seen:continue
            seen.add(at)
            if not base+first<=at<end:
                errors.append({'group':gi,'index':index,'at':at,'reason':'Frame outside group'});continue
            offset=word(d,at)
            if entry&0x80000000:
                records.append({'group':gi,'index':index,'offset':at,'fallback':True,'header_hex':d[at:at+16].hex()})
                continue
            width,height=d[at+5:at+7]
            maskbytes=width*math.ceil(height/8)
            mask=d[at+8:at+8+maskbytes]
            if not 8+maskbytes<=offset<=end-at:
                errors.append({'group':gi,'index':index,'at':at,'reason':'Invalid pixel offset','header_hex':d[at:at+32].hex()});continue
            cells=sum((int.from_bytes(mask[x*math.ceil(height/8):(x+1)*math.ceil(height/8)],'little')
                       & ((1<<height)-1 << (math.ceil(height/8)*8-height))).bit_count() for x in range(width)) if height else 0
            if not cells:
                records.append({'group':gi,'index':index,'offset':at,'fallback':False,
                                'header_size':offset,'header_hex':d[at:at+offset].hex(),
                                'width_cells':width,'height_cells':height,'occupied_cells':0,
                                'payload_status':'not-consumed; 27C568 branches before decoder for zero cells'})
                continue
            try:
                decoded=decompress(d[at+offset:end],limit=16*1024*1024,trailing=True)
                raw,consumed=decoded.data,decoded.consumed
            except ValueError as error:
                errors.append({'group':gi,'index':index,'at':at,'reason':str(error)});continue
            item={'group':gi,'index':index,'offset':at,'fallback':False,'header_size':offset,
                  'header_hex':d[at:at+offset].hex(),'width_cells':width,'height_cells':height,
                  'occupied_cells':cells,'decoded_size':len(raw),'consumed_size':consumed,
                  'decoded_sha256':hashlib.sha256(raw).hexdigest()}
            records.append(item)
            if len(raw)!=cells*512:
                errors.append({'group':gi,'index':index,'at':at,'reason':'Cell payload size differs','expected':cells*512,'actual':len(raw)});continue
            if width and height and cells and path.suffix!='.CNV':
                im=compose(raw,width,height,mask,original)
                fname=f'g{gi:02d}-f{index:03d}.png';im.save(folder/fname)
                images.append((fname,im))
    tw,th=168,210;cols=6;batch=36
    for page in range(math.ceil(len(images)/batch)):
        chosen=images[page*batch:page*batch+batch]
        canvas=Image.new('RGB',(cols*tw,math.ceil(len(chosen)/cols)*th),(25,25,25));dr=ImageDraw.Draw(canvas)
        for i,(label,im) in enumerate(chosen):
            im.thumbnail((tw-6,th-30));x=i%cols*tw;y=i//cols*th
            dr.text((x+3,y+4),label,fill='white');canvas.paste(im.convert('RGB'),(x+3,y+26))
        canvas.save(folder/f'contact-{page:03d}.png')
    result={'purpose':'sprite-container-structure-survey','path':str(path.relative_to(ROOT/'extracted')),
            'size':len(d),'sha256':hashlib.sha256(d).hexdigest(),'groups':groups,
            'reference_count':len(refs),'fallback_count':sum(r['fallback'] for r in refs),
            'physical_records':len(records),'own_pixel_records':sum(not r['fallback'] for r in records),
            'records':records,'references':refs,'errors':errors,'preview_pages':math.ceil(len(images)/batch)}
    (folder/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('groups','records','references','errors')})+f' errors={len(errors)}',flush=True)
    return result

if __name__=='__main__':
    paths=sorted((ROOT/'extracted/DATA/BASE').glob('*.BIN'))+sorted((ROOT/'extracted/DATA').glob('PL*/*.CNV'))
    results=[survey(path) for path in paths]
    (OUT/'inventory.json').write_text(json.dumps(results,indent=2)+'\n')
