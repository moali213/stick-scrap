#!/usr/bin/env python3
"""Stick Scrap weekly compilation.
  python3 compilation/build.py --saturday 2027-01-02 [--thumb id,id,id] [--thumb-text "8 FIGHTS"]
Joins every finished video completed Monday to Friday of that week (videos.json), skipping any already in log.json.
Writes compilation/out/<date>/ : compilation.mp4, thumbnail.jpg, chapters.txt, report.json. Never uploads."""
import argparse,json,math,os,re,subprocess as sp,datetime as dt
from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(H);F=os.path.join(H,'LuckiestGuy.ttf')
a=argparse.ArgumentParser();a.add_argument('--saturday',required=True);a.add_argument('--thumb');a.add_argument('--thumb-text');a=a.parse_args()
sat=dt.date.fromisoformat(a.saturday);assert sat.weekday()==5,'not a Saturday';mon=sat-dt.timedelta(5);fri=sat-dt.timedelta(1)
log=json.load(open(f'{H}/log.json'));done={v for e in log for v in e['videos']}
if any(e['saturday']==a.saturday for e in log):raise SystemExit(f'STOP: {a.saturday} is already in log.json')
V=[v for v in json.load(open(f'{H}/videos.json')) if mon<=dt.date.fromisoformat(v['completed'])<=fri and v['id'] not in done];V.sort(key=lambda v:v['completed'])
if not V:raise SystemExit('STOP: no finished videos for this week')
O=f'{H}/out/{a.saturday}';os.makedirs(O,exist_ok=True)
def run(*c):
    r=sp.run([str(x) for x in c],capture_output=True,text=True)
    if r.returncode:raise SystemExit(r.stderr[-1500:])
    return r.stdout+r.stderr
dur=lambda p:float(run('ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p))
lufs=lambda p:float(re.findall(r'I:\s+(-?[\d.]+) LUFS',run('ffmpeg','-hide_banner','-i',p,'-vn','-af','ebur128','-f','null','-'))[-1])
def text(d,xy,s,size,w,fill='#fff',o=8):
    f=ImageFont.truetype(F,size)
    while f.getlength(s)>w and size>20:size-=2;f=ImageFont.truetype(F,size)
    d.text(xy,s,font=f,fill=fill,anchor='mm',stroke_width=o,stroke_fill='#232136');return size
def side(v,i):
    im=Image.new('RGB',(1920,1080),v['colours'][0]);d=ImageDraw.Draw(im);d.rectangle([960,0,1920,1080],fill=v['colours'][1])
    ov=Image.new('RGBA',im.size,(0,0,0,0));e=ImageDraw.Draw(ov)
    for k in range(-4,14):e.polygon([(k*200,0),(k*200+90,0),(k*200-160,1080),(k*200-250,1080)],fill=(255,255,255,20))
    im.paste(Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB'));d=ImageDraw.Draw(im)
    d.rectangle([648,0,1271,1080],fill='#fff')
    l,r=re.split(r'\s+vs\s+',v['title'],maxsplit=1)
    for x,s in((324,l),(1596,r)):
        w=s.upper().split();L=[' '.join(w)] if len(w)<3 else [' '.join(w[:-1]),w[-1]]
        for n,t in enumerate(L):text(d,(x,540+(n-(len(L)-1)/2)*120),t,118,560,o=11)
    text(d,(324,420),f'FIGHT {i+1} OF {len(V)}',54,520,'#ffc53d');text(d,(1596,420),'VS',54,300,'#ffc53d');text(d,(324,1010),'STICK SCRAP',40,400,o=6)
    if i+1<len(V):text(d,(1596,985),'UP NEXT',32,400,'#ffc53d',5);text(d,(1596,1025),V[i+1]['title'].upper(),36,560,o=5)
    p=f'{O}/side{i}.png';im.save(p);return p
parts=[];t=0;ch=[];rep=[]
target=90e6*8/sum(dur(f"{R}/{v['file']}") for v in V)-170e3;mr=int(min(4.5e6,target))
for i,v in enumerate(V):
    s=f"{R}/{v['file']}";D=dur(s);n=round(D*60);g=max(-6,min(6,-14-lufs(s)));p=f'{O}/part{i}.mp4';D=n/60
    run('ffmpeg','-v','error','-y','-loop',1,'-framerate',60,'-i',side(v,i),'-i',s,'-filter_complex',
        f"[1:v]fps=60,scale=-2:1080:flags=lanczos,setsar=1[v];[0:v][v]overlay=(W-w)/2:0:eof_action=repeat,format=yuv420p,fade=t=in:d=0.12,fade=t=out:st={D-.18}:d=0.18[o];[1:a]volume={g}dB,alimiter=limit=0.89:level=false,aresample=48000,apad,afade=t=out:st={D-.15}:d=0.15[a]",
        '-map','[o]','-map','[a]','-frames:v',n,'-t',D,'-c:v','libx264','-preset','medium','-crf',19,'-maxrate',mr,'-bufsize',mr*2,'-g',120,'-video_track_timescale',60000,'-c:a','aac','-b:a','160k','-ar',48000,'-ac',2,p)
    parts.append(p);ch.append((t,v['title']));rep.append(dict(id=v['id'],title=v['title'],start=round(t,2),seconds=round(D,2),gain_db=round(g,2)));t+=D
open(f'{O}/list.txt','w').write(''.join(f"file '{p}'\n" for p in parts));out=f'{O}/compilation.mp4'
run('ffmpeg','-v','error','-y','-f','concat','-safe',0,'-i',f'{O}/list.txt','-c:v','copy','-c:a','aac','-b:a','160k','-af','aresample=async=1','-movflags','+faststart',out)
open(f'{O}/chapters.txt','w').write('\n'.join(f'{math.ceil(x-.05)//60}:{math.ceil(x-.05)%60:02d} {n}' for x,n in ch)+'\n')
# thumbnail: up to three big moments
ids=a.thumb.split(',') if a.thumb else [v['id'] for v in V[-3:]];T=[next(v for v in V if v['id']==i) for i in ids];im=Image.new('RGB',(1280,720),'#232136');w=1280/len(T)
for k,v in enumerate(T):
    fr=f'{O}/f{k}.png';run('ffmpeg','-v','error','-y','-ss',v['thumb_at'],'-i',f"{R}/{v['file']}",'-frames:v',1,fr);x=Image.open(fr).convert('RGB');cx,cy,cz=v.get('thumb_crop',[.5,.42,.85]);bw=1080*cz;bh=bw*720/(w+90);L=min(max(0,cx*1080-bw/2),1080-bw);U=min(max(0,cy*1920-bh/2),1920-bh)
    x=x.crop((int(L),int(U),int(L+bw),int(U+bh))).resize((int(w+90),720),Image.LANCZOS);m=Image.new('L',x.size,0);ImageDraw.Draw(m).polygon([(90 if k else 0,0),(x.width,0),(x.width-(90 if k<len(T)-1 else 0),720),(0,720)],fill=255);im.paste(x,(int(k*w-(45 if k else 0)),0),m)
d=ImageDraw.Draw(im)
for k in range(1,len(T)):d.line([(k*w+45,-5),(k*w-45,725)],fill='#fff',width=12)
text(d,(640,628),(a.thumb_text or f'{len(V)} FIGHTS').upper(),170,1180,'#ffc53d',16);im.save(f'{O}/thumbnail.jpg',quality=90)
# checks
D=dur(out);bl=run('ffmpeg','-hide_banner','-i',out,'-vf','blackdetect=d=0.5:pix_th=0.05','-af','silencedetect=n=-50dB:d=1.5','-f','null','-');st=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',out))['streams'];vs=next(s for s in st if s['codec_type']=='video');au=next(s for s in st if s['codec_type']=='audio')
E=dict(saturday=a.saturday,week=[str(mon),str(fri)],videos=rep,seconds=round(D,2),expected=round(t,2),size_mb=round(os.path.getsize(out)/1e6,1),width=vs['width'],height=vs['height'],fps=vs['r_frame_rate'],loudness=lufs(out),part_loudness=[lufs(p) for p in parts],black_gaps=bl.count('black_start'),silent_gaps=bl.count('silence_start'),av_diff=round(abs(float(vs['duration'])-float(au['duration'])),3),decode_errors=len(run('ffmpeg','-v','error','-i',out,'-f','null','-').strip()))
E['ok']=abs(D-t)<.3 and (E['width'],E['height'])==(1920,1080) and E['size_mb']<99 and abs(E['loudness']+14)<1.5 and max(E['part_loudness'])-min(E['part_loudness'])<1.5 and not E['black_gaps'] and not E['silent_gaps'] and E['av_diff']<.15 and not E['decode_errors'] and os.path.getsize(f'{O}/thumbnail.jpg')<2e6
json.dump(E,open(f'{O}/report.json','w'),indent=1)
for p in parts+[f'{O}/list.txt']+[f'{O}/side{i}.png' for i in range(len(V))]+[f'{O}/f{k}.png' for k in range(len(T))]:os.remove(p)
print(json.dumps(E,indent=1));print(open(f'{O}/chapters.txt').read())
