"""Chris's 6-row rule: keep title/header/day numbers at normal size, drop the 6th week, stretch the 5 remaining rows to fill.
usage: python3 template6.py IN.jpg OUT.jpg"""
import sys
from PIL import Image
import numpy as np
def lines(im):
    a=np.array(im.convert('L'))<160; v=a[:,30:150].mean(1); out=[]
    for i,x in enumerate(v):
        if x>.6 and (not out or i-out[-1][-1]>3): out.append([i])
        elif x>.6: out[-1].append(i)
    return [g[0] for g in out if g[0]>200]
def build(src,dst):
    im=Image.open(src).convert('RGB'); W,H=im.size; ys=lines(im)
    if len(ys)<7: im.save(dst,quality=95); return False
    top,bottom=ys[0],ys[-1]; T=[round(top+(bottom-top)*r/5) for r in range(6)]
    out=im.copy(); NUM=27
    for r in range(5):
        s0,s1=ys[r],ys[r+1]; d0,d1=T[r],T[r+1]
        out.paste(im.crop((0,s0,W,s0+NUM)),(0,d0))
        body=im.crop((0,s0+NUM,W,s1)).resize((W,d1-d0-NUM),Image.NEAREST)
        out.paste(body,(0,d0+NUM))
    out.paste(im.crop((0,bottom,W,H)),(0,bottom))
    # copyright from the dropped last row's bottom-right corner
    out.paste(im.crop((1017,bottom-22,1184,bottom)),(1017,bottom-22))
    out.save(dst,quality=95); return True
if __name__=='__main__': print(build(sys.argv[1],sys.argv[2]))
