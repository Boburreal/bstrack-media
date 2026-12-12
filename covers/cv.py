import sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
CREAM=(245,236,218); GOLD=(242,166,90); NAVY=(14,16,34)
N='f/node_modules/@fontsource/'
def font(p,px): return ImageFont.truetype(N+p,px)
thin=lambda px:font('montserrat/files/montserrat-latin-300-normal.woff',px)
bold=lambda px:font('montserrat/files/montserrat-latin-700-normal.woff',px)
serif=lambda px:font('playfair-display/files/playfair-display-latin-400-italic.woff',px)
script=lambda px:font('great-vibes/files/great-vibes-latin-400-normal.woff',px)
# clean part of each frame (no track title, no spectrum): top, bottom
SRC={'ulug':('ulugdonish_reel',200,1500),'life':('BStrack_reel_1210_teaser',0,1440),'shofik':('BStrack_reel_1211_teaser',0,1440),'tehran':('BStrack_Tehran_Reel_v3',320,1475),'storm':('BStrack_Thunderstorm_Reel',60,1500)}
def base(k):
    n,y0,y1=SRC[k]; im=Image.open(n+'.png').convert('RGB'); h=y1-y0; w=min(1080,round(h*0.75)); x=(1080-w)//2
    mid=im.crop((x,y0,x+w,y1)).resize((1080,1440),Image.LANCZOS)
    full=mid.resize((1080,1920)).filter(ImageFilter.GaussianBlur(40)); full.paste(mid,(0,240))
    g=Image.new('L',(1,1920),0)
    for y in range(1920): g.putpixel((0,y),int(225*min(1,max(0,(y-1150)/480))))
    full.paste(Image.new('RGB',full.size,NAVY),(0,0),g.resize(full.size)); return full
def spaced(d,t,f,cx,y,col,sp):
    ws=[d.textlength(c,font=f) for c in t]; x=cx-(sum(ws)+sp*(len(t)-1))/2
    for c,w in zip(t,ws): d.text((x,y),c,font=f,fill=col,anchor='ls'); x+=w+sp
def mark(im,v):
    d=ImageDraw.Draw(im)
    if v==1:
        d.line((490,1490,590,1490),fill=GOLD,width=4); spaced(d,'ATMOSTRACK',thin(58),540,1585,CREAM,22)
    elif v==2:
        d.text((540,1565),'atmostrack',font=serif(112),fill=CREAM,anchor='ms'); d.ellipse((533,1603,547,1617),fill=GOLD)
    elif v==3:
        d.text((540,1580),'Atmostrack',font=script(170),fill=CREAM,anchor='ms')
    else:
        for i,h in enumerate([18,34,58,40,74,48,28,52,22]): d.rounded_rectangle((440+i*23,1465-h/2,451+i*23,1465+h/2),5,fill=GOLD)
        a,b=bold(88),thin(88); wa=d.textlength('atmos',font=a); x=540-(wa+d.textlength('track',font=b))/2
        d.text((x,1595),'atmos',font=a,fill=CREAM,anchor='ls'); d.text((x+wa,1595),'track',font=b,fill=GOLD,anchor='ls')
    return im
