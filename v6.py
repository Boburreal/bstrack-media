#!/usr/bin/env python3
"""BStrack v5 = v4, but the long video loops FORWARD with dissolves (wide.loop = clip made beforehand), no ping-pong.
v6: optional plan keys start, first_beat, cut_beats[], cta_cut, clips.s (slowed vertical)
v5.py plan.json s|w out.mp4 [--sheet img]"""
import sys, json, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
P=json.load(open(sys.argv[1])); WIDE=sys.argv[2]=="w"; OUT=sys.argv[3]; FPS=24
W,H=(1920,1080) if WIDE else (1080,1920); CREAM,GOLD,WHITE=(245,236,218),(242,166,90),(255,255,255); FONTS="/usr/share/fonts/opentype/inter/"
def pcm(s,d): return np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-ss",str(s),"-t",str(d),"-i",P["track"],"-ac","1","-ar","22050","-f","s16le","-"]),np.int16).astype(np.float32)/32768
def load(f,w,h): return np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",f,"-r",str(FPS),"-f","rawvideo","-pix_fmt","bgr24","-"]),np.uint8).reshape((-1,h,w,3))
B=P["beat"]; lb=P["lead_beats"]; tot=lb+4*P["bars"]
if WIDE:
    S0=0.; L=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",P["track"]])); N=int(L*FPS)
else:
    S0=P["drop"]-lb*B; N=int(round(tot*B*FPS)); cuts=[0]+[int(round(k*B*FPS)) for k in range(lb,tot,P["beats_per_shot"])]+[N]
    if "cut_beats" in P: S0=P["start"]; c=np.cumsum(P["cut_beats"]); N=int(round(c[-1]*B*FPS)); cuts=[0]+[int(round((P["first_beat"]-S0+k*B)*FPS)) for k in c[:-1]]+[N]
L=N/FPS; print("start %.2f len %.2f"%(S0,L))
au=np.pad(pcm(S0,L+1),(0,44100)); NF=2048; fr=np.fft.rfftfreq(NF,1/22050); NB=56; ed=np.geomspace(50,9000,NB+1); ce=np.sqrt(ed[1:]*ed[:-1]); sp=np.zeros((N,NB)); lw=np.zeros(N); wn=np.hanning(NF)
for i in range(N):
    s=int(i*22050/FPS); m=np.abs(np.fft.rfft(au[s:s+NF]*wn)); lw[i]=m[(fr>40)&(fr<140)].mean()
    for b in range(NB): q=(fr>=ed[b])&(fr<ed[b+1]); sp[i,b]=m[q].mean() if q.any() else np.interp(ce[b],fr,m)
sp=np.log1p(sp*4); sp=np.clip(sp/np.percentile(sp,98),0,1); o_=np.maximum(0,np.diff(lw,prepend=lw[0])); o_/=np.percentile(o_,99)+1e-6; kk=np.zeros(N)
for i in range(N):
    if i: sp[i]=np.maximum(sp[i],sp[i-1]*.78)
    kk[i]=max(min(1,o_[i]),kk[i-1]*.83 if i else 0)
F=lambda n,s: ImageFont.truetype(FONTS+n+".otf",s)
TX,MX=(P["wide"]["tx"],P["wide"]["maxw"]) if WIDE else (W/2,960)
def fit(t,n,s,g):
    while sum(F(n,s).getlength(c) for c in t)+s*g*(len(t)-1)>MX: s-=2
    return F(n,s),s*g
def layer(items,y0,y1):
    def one(sh):
        im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
        for yy,t,n,s,g,col in items:
            if not t: continue
            f,gg=fit(t,n,s,g); ws=[f.getlength(c) for c in t]; x=TX-(sum(ws)+gg*(len(t)-1))/2
            for c,v in zip(t,ws): d.text((x,yy),c,font=f,fill=(0,0,0,185) if sh else col+(255,),anchor="ls"); x+=v+gg
        return im
    s=Image.fromarray(cv2.GaussianBlur(np.array(one(True)),(0,0),8)); s.alpha_composite(one(False)); t=np.array(s)[y0:y1]; al=cv2.merge([t[...,3]]*3)
    return y0,y1,cv2.multiply(t[...,2::-1].copy(),al,scale=1/255),al
T,SU,A=P["title"].upper(),P.get("sub","").upper(),P["artist"].upper()
if WIDE:
    ty,BY=P["wide"]["ty"],P["wide"]["by"]
    T1=[layer([(ty,T,"Inter-Light",96,.16,CREAM),(ty+74,SU,"Inter-Light",50,.22,CREAM),(ty+(136 if SU else 78),A,"Inter-Medium",30,.2,GOLD)],ty-110,ty+170),layer([(BY+100,"@atmostrack","Inter-Medium",36,.05,WHITE)],BY+50,BY+130)]
else:
    BY=1400; T1=[layer([(1170,T,"Inter-Light",96,.14,CREAM),(1244,SU,"Inter-Light",54,.22,CREAM),(1306 if SU else 1244,A,"Inter-Medium",32,.2,GOLD),(1500,"@atmostrack","Inter-Medium",36,.05,WHITE)],1060,1540)]
    T2=[layer([(1200,P["cta"],"Inter-Medium",62,.02,CREAM),(1290,"@atmostrack","Inter-Bold",70,.03,GOLD)],1060,1540)]; CTA=cuts[P["cta_cut"]] if "cta_cut" in P else N-int(8*B*FPS)
def text(o,Ts,k=1):
    for y0,y1,c,al in Ts:
        if k<1: c=cv2.convertScaleAbs(c,alpha=k); al=cv2.convertScaleAbs(al,alpha=k)
        o[y0:y1]=cv2.add(cv2.multiply(o[y0:y1],255-al,scale=1/255),c)
def bars(o,i):
    X0=int(TX)-330; m=np.zeros((140,660),np.uint8)
    for b in range(NB):
        h=max(5,sp[i,b]*90); x=330-NB*5.1+b*10.2; cv2.rectangle(m,(int(x*16),int((70-h/2)*16)),(int((x+5)*16),int((70+h/2)*16)),255,-1,cv2.LINE_AA,4)
    r=o[BY-70:BY+70,X0:X0+660]; m3=cv2.merge([m]*3); o[BY-70:BY+70,X0:X0+660]=cv2.add(cv2.multiply(r,255-m3,scale=1/255),cv2.multiply(np.full_like(r,GOLD[::-1]),m3,scale=1/255))
def sharp(o,a): return cv2.addWeighted(o,1+a,cv2.resize(cv2.GaussianBlur(cv2.resize(o,(W//2,H//2),interpolation=cv2.INTER_AREA),(0,0),1.1),(W,H)),-a,0)
if WIDE:
    src=load(P["wide"]["loop"],1280,720); x=np.arange(W)/W; g=np.clip((.50-x)/.42,0,1); g=g*g*(3-2*g)*P["wide"].get("dark",.42); G=np.repeat(np.repeat(g[None,:,None],H,0),3,2)
    XF=int(P["wide"].get("xf",1.5)*FPS); PER=len(src)-XF   # last XF frames dissolve into the first XF
else:
    src={"v":load(P["clips"]["v"],720,1280),"h":load(P["clips"]["h"],1280,720)}; src.update({"s":load(P["clips"]["s"],720,1280)} if "s" in P["clips"] else {}); y=np.arange(H)/H; g=np.clip((y-.46)/.22,0,1); g=g*g*(3-2*g)*.62; G=np.repeat(np.repeat(g[:,None,None],W,1),3,2)
GI=(255*(1-G)).astype(np.uint8); GC=(G*np.array([0x22,0x10,0x0E])).astype(np.uint8); grad=lambda o: cv2.add(cv2.multiply(o,GI,scale=1/255),GC)
def shot(s,j,m,kick,first):
    f=src[s["c"]]; h,w0=f.shape[1:3]; i=min(int(s["t"]*FPS)+j,len(f)-1)
    z=s.get("z",1)*(1+.05*j/m)*(1+.022*kick)*(1 if first else 1+.05*np.exp(-j/2.5)); ch=h/z; cw=ch*9/16
    cx=min(max(s.get("cx",.5)*w0,cw/2),w0-cw/2); cy=min(max(s.get("cy",.5)*h,ch/2),h-ch/2); q=W/cw
    o=sharp(cv2.warpAffine(f[i],np.float32([[q,0,W/2-cx*q],[0,q,H/2-cy*q]]),(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),.4)
    return grad(o if first else cv2.convertScaleAbs(o,beta=16*np.exp(-j/1.6)))
cache={}
def frame(i):
    if WIDE:
        k=i%PER
        if i>=PER and k<XF: key=(k,1)
        else: key=(k,0)
        if key not in cache:
            f=src[k]
            if key[1]: a=(k+1)/(XF+1); a=a*a*(3-2*a); f=cv2.addWeighted(f,a,src[PER+k],1-a,0)
            cache[key]=grad(sharp(cv2.resize(f,(W,H),interpolation=cv2.INTER_LANCZOS4),.35))
        o=cv2.warpAffine(cache[key],cv2.getRotationMatrix2D((W/2,H/2),0,1+.02*kk[i]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT); text(o,T1)
    else:
        n=max(j for j in range(len(cuts)-1) if cuts[j]<=i); o=shot(P["shots"][n%len(P["shots"])],i-cuts[n],cuts[n+1]-cuts[n],kk[i],n==0); k=np.clip((i-CTA)/6,0,1)
        if k<1: text(o,T1,1-k)
        if k>0: text(o,T2,k)
    bars(o,i); return o
if "--sheet" in sys.argv:
    if WIDE: cv2.imwrite(sys.argv[-1],np.vstack([np.hstack([cv2.resize(frame(i),(960,540),interpolation=cv2.INTER_AREA) for i in r]) for r in ((1440,1500),(PER*5+XF//2,1632))]))
    else: cv2.imwrite(sys.argv[-1],np.hstack([cv2.resize(frame((cuts[j]+cuts[j+1])//2),(270,480),interpolation=cv2.INTER_AREA) for j in range(len(cuts)-1)]))
    sys.exit()
af=f"afade=t=in:d=0.3,afade=t=out:st={L-1.5}:d=1.5" if WIDE else f"afade=t=in:d=0.03,afade=t=out:st={L-.15}:d=0.15"
r=P["wide"].get("kbps",3200); vf=f"fade=t=in:d=1,fade=t=out:st={L-2.5}:d=2.5" if WIDE else "null"; rate=["-b:v",f"{r}k","-maxrate",f"{int(r*1.3)}k","-bufsize",f"{r*2}k"] if WIDE else ["-crf","18"]
ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-ss",str(S0),"-t",str(L),"-i",P["track"],"-map","0:v","-map","1:a","-vf",vf,"-af",af,"-c:v","libx264","-preset","medium" if not WIDE else "veryfast",*rate,"-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-movflags","+faststart",OUT],stdin=subprocess.PIPE)
for i in range(N): ff.stdin.write(frame(i).tobytes())
ff.stdin.close(); sys.exit(ff.wait())
