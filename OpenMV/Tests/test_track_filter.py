"""Host tests for the actual matcher; RGB fixture segmentation approximates LAB."""
import ast
import json
import sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "main.py"
tree = ast.parse(SOURCE.read_text(encoding="utf8"))
assign_names = {"TEMPLATE_SIZE", "ACCEPT_SCORE", "MIN_SCORE_GAP", "VIEW_CONFIG", "LETTERS", "EXPECTED_HOLES", "REFERENCE_MASKS"}
body = [n for n in tree.body if isinstance(n, ast.FunctionDef) or
        isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in assign_names for t in n.targets)]

class Frame:
    def __init__(self, source, height=None, pixformat=None):
        self.im = source if isinstance(source, Image.Image) else Image.new("L", (source, height))
    def width(self): return self.im.width
    def height(self): return self.im.height
    def get_pixel(self, point): return self.im.getpixel(point)
    def set_pixel(self, point, value): self.im.putpixel(point, value)
    def clear(self): self.im.paste(0, (0,0,self.width(),self.height()))
    def copy(self, roi):
        x,y,w,h=roi
        return Frame(self.im.crop((x,y,x+w,y+h)))
    def binary(self, thresholds):
        data=np.array(self.im).astype(int)
        mask=(data[:,:,0]>90)&(data[:,:,0]>data[:,:,1]*1.7)&(data[:,:,0]>data[:,:,2]*1.7)
        self.im=Image.fromarray((mask*255).astype("uint8"))
    def find_blobs(self, thresholds, roi, pixels_threshold, area_threshold, **kwargs):
        mask=self.copy(roi);mask.binary(thresholds)
        labels,count=ndimage.label(np.array(mask.im)>0, np.ones((3,3)))
        blobs=[]
        for index, region in enumerate(ndimage.find_objects(labels),1):
            if region is None: continue
            ys,xs=region
            pixels=int(np.sum(labels[region]==index))
            rect=(xs.start+roi[0],ys.start+roi[1],xs.stop-xs.start,ys.stop-ys.start)
            if pixels>=pixels_threshold and rect[2]*rect[3]>=area_threshold:
                blobs.append(SimpleNamespace(rect=rect,pixels=pixels))
        return blobs

ns={"image":SimpleNamespace(Image=Frame, GRAYSCALE=1),"view":"TOP"}
exec(compile(ast.Module(body=body,type_ignores=[]),str(SOURCE),"exec"),ns)
ns["templates"]=ns["REFERENCE_MASKS"]
manifest=json.loads((ROOT/"Tests/vision_fixtures/manifest.json").read_text())
failures=[]
for name,expected in manifest:
    frame=Frame(Image.open(ROOT/"Tests/vision_fixtures"/(name+".bmp")).convert("RGB"))
    blob,patch,letter,score,gap=ns["select_glyph"](frame)
    print(name, "expected",expected,"got",letter,"score",round(score,3))
    if letter!=expected: failures.append(name)
assert not failures, failures
assert ns["same_target"]((10,10,20,30),(12,11,20,30))
assert not ns["same_target"]((10,10,20,30),(100,100,20,30))
print("PASS",len(manifest),"labelled fixtures; full-scene tests use approximate RGB segmentation")
