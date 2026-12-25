"""Shorts -> nomsiz Reel: known static text is un-blended + inpainted, Uzbek CTA added. reel.py in out style(v4|mk) json [--still t img]"""
import sys,json,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
src,out,style,P=sys.argv[1],sys.argv[2],sys.argv[3],json.loads(sys.argv[4])
W,H=1080,1920;F="/usr/share/fonts/opentype/inter/";CR,GO,WH=(245,236,218),(242,166,90),(255,255,255)
font=lambda n,s:ImageFont.truetype(F+n+".otf",s)
def lay(items,sha):
    # items: (y,text,font,size,gap px or ratio,color)
    def one(sh):
        im=Image.new("RGBA",(W,H));d=ImageDraw.Draw(im)
        for y,t,n,s,g,c in items:
            if style=="v4" or g<1:
                while sum(font(n,s).getlength(q) for q in t)+s*g*(len(t)-1)>960:s-=2
                gg=s*g
            else:gg=g
            f=font(n,s);ws=[f.getlength(q) for q in t];x=W/2-(sum(ws)+gg*(len(t)-1))/2
            for q,w in zip(t,ws):d.text((x,y),q,font=f,fill=(0,0,0,sha) if sh else c+(255,),anchor="ls");x+=w+gg
        return im
    s=Image.fromarray(cv2.GaussianBlur(np.array(one(1)),(0,0),8));s.alpha_composite(one(0));a=np.array(s).astype(np.float32)
    al=a[...,3:]/255;return a[...,2::-1]*al,al
def prep(L):
    ys=np.where(L[1].max((1,2))>.004)[0];y0,y1=ys[0]-12,ys[-1]+12;return y0,y1,L[0][y0:y1],L[1][y0:y1]
def clean(o,L,k=1):
    if k<=0:return
    y0,y1,c,a=L;c=c*k;a=a*k;z=o[y0:y1].astype(np.float32)
    u=np.clip((z-c)/np.maximum(1-a,.35),0,255).astype(np.uint8)
    m=cv2.dilate((a[...,0]>.42*min(1,k+.2)).astype(np.uint8),np.ones((7,7),np.uint8))
    r=cv2.inpaint(u,m,5,cv2.INPAINT_TELEA);b=cv2.GaussianBlur(r,(0,0),3);mm=cv2.GaussianBlur(m.astype(np.float32),(0,0),2)[...,None];o[y0:y1]=(r*(1-mm)+b*mm).astype(np.uint8)
def put(o,L,k):
    y0,y1,c,a=L;o[y0:y1]=np.clip(o[y0:y1]*(1-a*k)+c*k,0,255).astype(np.uint8)
fps=P["fps"];S=P.get("ss",0);L=P["len"];N=int(round(L*fps))
if style=="v4":
    old=[prep(lay([(y,t.upper(),n,s,g,c) for y,t,n,s,g,c in [(1170,P["title"],"Inter-Light",96,.14,CR),(1244,P["sub"],"Inter-Light",54,.22,CR),(1306,P["artist"],"Inter-Medium",32,.2,GO)] if t],185))]
    oc=prep(lay([(1200,"Full version on Telegram","Inter-Medium",62,.02,CR)],185));nc=prep(lay([(1200,"To'liq versiyasi Telegramda","Inter-Medium",62,.02,CR)],185));CTA=N-int(8*P["beat"]*fps)
else:
    old=[prep(lay([(250,P["title"].upper(),"Inter-Light",96,.2,CR),(325,P["artist"].upper(),"Inter-Medium",36,8,GO)],170))] if P.get("title") else []
    nc=prep(lay([(250,"To'liq versiyasi Telegramda","Inter-Medium",62,1.24,CR),(345,"@atmostrack","Inter-Bold",74,2.2,GO)],185));CTA=N-int(4.2*fps)
def do(o,i):
    k=min(1,max(0,(i-CTA)/6))
    if style=="v4":
        for l in old:clean(o,l,1-k)
        clean(o,oc,k)
    else:
        for l in old:clean(o,l)
    if k>0:put(o,nc,k)
    return o
if "--still" in sys.argv:
    ims=[]
    for t in sys.argv[sys.argv.index("--still")+1].split(","):
        b=subprocess.check_output(["ffmpeg","-v","error","-ss",str(S+float(t)),"-i",src,"-frames:v","1","-f","rawvideo","-pix_fmt","bgr24","-"]);ims.append(do(np.frombuffer(b,np.uint8).reshape(H,W,3).copy(),int(float(t)*fps))[::2,::2])
    cv2.imwrite(sys.argv[-1],np.hstack(ims));sys.exit()
r=subprocess.Popen(["ffmpeg","-v","error","-ss",str(S),"-t",str(L),"-i",src,"-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
au=["-c:a","copy"] if style=="v4" else ["-af",f"afade=t=in:d=0.05,afade=t=out:st={L-.4}:d=0.4","-c:a","aac","-b:a","256k"]
w=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","1080x1920","-r",str(fps),"-i","-","-ss",str(S),"-t",str(L),"-i",src,"-map","0:v","-map","1:a","-c:v","libx264","-preset","medium","-crf","17","-pix_fmt","yuv420p",*au,"-movflags","+faststart",out],stdin=subprocess.PIPE)
for i in range(N):
    b=r.stdout.read(W*H*3)
    if len(b)<W*H*3:break
    w.stdin.write(do(np.frombuffer(b,np.uint8).reshape(H,W,3).copy(),i).tobytes())
w.stdin.close();w.wait();print(out,i+1)
