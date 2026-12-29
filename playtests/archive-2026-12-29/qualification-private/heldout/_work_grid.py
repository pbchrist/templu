
from PIL import Image, ImageDraw
from pathlib import Path
import shutil
root=Path("/workspace/playtests/directive/heldout")
for p in (root/"heldout").glob("*.jpg"):
    shutil.copy2(p, root/p.name)
work=root/"_work"
work.mkdir(exist_ok=True)
stems=sorted(p.name[:-10] for p in root.glob("*_first.jpg"))
print(len(stems), stems)
for i,s in enumerate(stems//1 if isinstance(stems,int) else stems):
    pass

def grid(im):
    im=im.convert("RGBA")
    ov=Image.new("RGBA",im.size,(0,0,0,0))
    d=ImageDraw.Draw(ov)
    w,h=im.size
    for k in range(1,20):
        a=110 if k%2==0 else 45
        d.line([(k*w/20,0),(k*w/20,h)],fill=(255,255,255,a))
        d.line([(0,k*h/20),(w,k*h/20)],fill=(255,255,255,a))
        if k%2==0:
            for yy in (2, h//2):
                d.text((k*w/20+2,yy),str(k*5),fill=(255,255,0,255))
            for xx in (2,w-20):
                d.text((xx,k*h/20+1),str(k*5),fill=(0,255,255,255))
    return Image.alpha_composite(im,ov).convert("RGB")

for j in range(0,len(stems),2):
  group=stems[j:j+2]
  sheet=Image.new("RGB",(1280,416*len(group)),"white")
  d=ImageDraw.Draw(sheet)
  for i,s in enumerate(group):
    for k,side in enumerate(("first","final")):
        im=Image.open(root/f"{s}_{side}.jpg")
        assert im.size==(640,400), im.size
        sheet.paste(grid(im),(640*k,416*i+16))
        d.text((640*k+4,416*i+2),f"{s}_{side}",fill="black")
  sheet.save(work/f"g{j//2:02d}.jpg",quality=92)
