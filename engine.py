"""Local, offline Reels renderer. Python standard library + FFmpeg with libass."""
from __future__ import annotations
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
import os, json, tempfile, subprocess, shutil, sys, math, textwrap, re
from functools import lru_cache
from contextlib import contextmanager

ROOT=Path(__file__).resolve().parent
MEDIA=ROOT/'media'
SHOTS={'Рассвет':'dawn.mp4','Море':'coast.mp4','Глубина':'deep.mp4'}
STYLES={'Журнал':('Lora','Lora',False,False,114),
        'Кино':('Manrope','Manrope',True,False,106),
        'Курсив':('CormorantGaramond','Cormorant Garamond',False,True,132)}
WIDTHS=json.loads((ROOT/'fonts'/'widths.json').read_text(encoding='utf-8'))
PHOTOS={'.jpg','.jpeg','.png','.webp','.bmp'}
MOVIES={'.mp4','.mov','.webm','.mkv','.m4v','.avi'}
AUDIOS={'.mp3','.m4a','.ogg','.wav','.aac','.flac','.opus'} | MOVIES
DURATIONS=(9,10,12,15)
@dataclass
class Project:
    texts:list[str]
    shots:list[str]
    brand:str=''
    style:str='Журнал'
    seconds:int=12
    music:str='Волны'
    voice:str=''
    quality:int=1080

def example(n=0):
    if n==1:
        return Project(['Вдохновение в движении', 'Море и свет', 'Создавайте свою историю'],
                       ['Глубина','Море','Рассвет'],'BROREELS','Кино',12)
    if n==2:
        return Project(['Идея', 'Красивый кадр', 'Готовый ролик'],
                       ['Рассвет','Глубина','Море'],'BROREELS','Курсив',12)
    return Project(['Три сцены.', 'Одна история.', 'Сделано локально.'],
                   ['Рассвет','Глубина','Море'],'BROREELS','Журнал',12)

def find_ffmpeg():
    if os.name=='nt':
        folders=[ROOT,ROOT.parent,Path.home()/'Desktop']
        if os.getenv('OneDrive'): folders.append(Path(os.environ['OneDrive'])/'Desktop')
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as key:
                folders.append(Path(os.path.expandvars(winreg.QueryValueEx(key,'Desktop')[0])))
        except (ImportError,OSError): pass
        for parent in dict.fromkeys(folders):
            for sub in ('','Montage/', 'Montage-Win11/Montage/', '*/Montage-Win11/Montage/'):
                try:
                    files=sorted(parent.glob(sub+'app/tools/ffmpeg-*/bin/ffmpeg.exe'),reverse=True)
                    if files: return str(files[0].resolve())
                except OSError: pass
    return shutil.which('ffmpeg')

def visible(text):
    # Prevent user-supplied strings from becoming ASS override codes.
    return str(text).replace('\\','＼').replace('{','｛').replace('}','｝').replace('\r','').replace('\x00','').strip()
def measure(line,key,size,tracking=0):
    d=WIDTHS[key]
    return sum(d.get(c,.84) for c in line)*size + tracking*max(0,len(line)-1)

def layout(raw,style):
    key,family,bold,italic,largest=STYLES[style]
    txt=visible(raw)
    if not txt: return [],largest
    if len(txt)>120: raise ValueError('В одной сцене можно написать до 120 знаков.')
    paragraphs=[q.split() for q in txt.split('\n') if q.strip()]
    if len(paragraphs)>5: raise ValueError('Оставьте не больше пяти строк в сцене.')
    maxw=748 if not italic else 727
    for size in range(largest,44,-2):
        lines=[]
        for words in paragraphs:
            bits=[]
            for word in words:
                part=''
                for c in word:
                    if measure(part+c,key,size)>maxw and part:
                        bits.append(part)
                        part=''
                    part+=c
                if part:bits.append(part)
            @lru_cache(None)
            def wrap(start):
                if start==len(bits): return 0,[]
                best=(float('inf'),[])
                for j in range(start+1,len(bits)+1):
                    line=' '.join(bits[start:j])
                    width=measure(line,key,size)
                    if width>maxw:break
                    cost,more=wrap(j)
                    extra=1.0 if j<len(bits) and len(bits[j-1])<=2 else 0
                    score=cost+1.8+(1-width/maxw)**2+extra
                    if score<best[0]:best=(score,[line]+more)
                return best
            lines+=wrap(0)[1]
        if lines and len(lines)<=5 and len(lines)*size<=352: return lines,size
    raise ValueError('Текст не помещается. Сократите фразу или уберите ручные переносы.')

def stamp(s):
    c=int(round(s*100))
    return f'{c//360000}:{c//6000%60:02}:{c//100%60:02}.{c%100:02}'

def captions(project, only=None):
    key,name,bold,italic,_=STYLES[project.style]
    events=[]
    def event(layer,a,b,style,tags,body):
        events.append('Dialogue: %d,%s,%s,%s,,0,0,0,,{%s}%s'%(layer,stamp(a),stamp(b),style,tags,body))
    header=f'''[Script Info]
Title: BroReels
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,{name},108,&H00F6FCFF,&H00FFFFFF,&H9A190B04,&H48160903,{-int(bold)},{-int(italic)},0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Brand,Manrope,33,&H00C4E5FF,&H00FFFFFF,&H88060000,&H68000000,-1,0,0,0,100,100,7,0,1,0,1,5,0,0,0,1
Style: Line,Manrope,30,&H00C4E5FF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    unit=project.seconds/3
    brand=' '.join(visible(project.brand).upper().split())
    if len(brand)>30:raise ValueError('В подписи можно оставить до 30 знаков.')
    bst=min(38,int((735-len(brand)*7)/max(.01,measure(brand,'Manrope',1))))
    for idx,words in enumerate(project.texts):
        if only is not None and idx!=only:continue
        lines,size=layout(words,project.style)
        start=unit*idx if only is None else -1.8
        end=start+unit-.055
        gap=int(size*(.98 if italic else .99))
        center=1046 if brand else 1016
        yy=round(center-(len(lines)-1)*gap/2)
        by=yy-round(size*.55)-87 if lines else 1010
        if brand:
            event(3,start+.06 if only is None else 0,end,'Brand',
                rf'\pos(540,{by})\fs{bst}\fad({380 if only is None else 0},300)',brand)
            if lines:
                line_y=by+48
                event(3,start+.13 if only is None else 0,end,'Line',
                  rf'\pos(480,{line_y})\fad({500 if only is None else 0},290)\p1',
                  'm 0 4 l 44 4 44 6 0 6 m 54 5 l 60 0 66 5 60 10 m 76 4 l 120 4 120 6 76 6')
        for j,line in enumerate(lines):
            y=yy+j*gap
            at=start+.12+j*.105
            if only is None:
                pos=rf'\move(540,{y+27},540,{y},0,630)\fad(445,310)'
            else:pos=rf'\pos(540,{y})';at=0
            event(1,at,end,'Title',pos+rf'\fs{size}\blur9\1c&H150B00&\1a&H55&\shad3',line)
            event(2,at,end,'Title',pos+rf'\fs{size}',line)
    return header+'\n'.join(events)+'\n'

def file_input(value,allowed):
    src=Path(value).expanduser().resolve()
    if src.suffix.lower() not in allowed or not src.is_file():
        raise ValueError('Не удалось открыть локальный файл «'+src.name+'».')
    return src

def win_hidden():
    return getattr(subprocess,'CREATE_NO_WINDOW',0)
@contextmanager
def materials(project,only=None):
    with tempfile.TemporaryDirectory(prefix='broreels-') as d:
        wd=Path(d)
        (wd/'titres.ass').write_text(captions(project,only),encoding='utf-8-sig')
        (wd/'font').mkdir()
        for f in (ROOT/'fonts').glob('*.ttf'):shutil.copyfile(f,wd/'font'/f.name)
        yield wd

def args(ff,pr,preview=None,thumb=324):
    if pr.seconds not in DURATIONS or pr.quality not in (720,1080,2160):raise ValueError('Проверьте длительность и качество.')
    w=thumb if preview is not None else pr.quality
    h=w*16//9
    dur=pr.seconds
    u=dur/3
    ff0=[str(ff),'-v','error','-nostdin','-hide_banner','-filter_complex_threads','3']
    parts=[]
    parts_in=[]
    full=preview is None
    def addfile(path,opts=()):
        parts_in.extend(['-protocol_whitelist','file,pipe','-threads','2',*opts,'-i',str(path)])
    # Each scene has a 0.3 second handle on each interior cut.
    idxs=range(3) if full else [preview]
    for i,idx in enumerate(idxs):
        name=pr.shots[idx]
        src=MEDIA/SHOTS[name] if name in SHOTS else file_input(name,PHOTOS|MOVIES)
        still=src.suffix.lower() in PHOTOS
        frames=round(30*u)+(18 if i==1 else 9)
        opt=[]
        if full and not still and name not in SHOTS:opt=['-stream_loop','-1']
        if not full and name in SHOTS:opt=['-ss','1.5']
        addfile(src,opt)
        crop="crop=w='trunc(min(iw,ih*9/16)/2)*2':h='trunc(min(ih,iw*16/9)/2)*2'"
        if full and still:
            zoom=f"scale={w*2 if w<2160 else (w*6//5)//2*2}:{h*2 if w<2160 else (h*6//5)//2*2}:flags=lanczos,zoompan=z='1+0.054*on/{frames}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={frames}:s={w}x{h}:fps=30"
        else:zoom=f'fps=30,scale={w}:{h}:flags=lanczos' if full else f'scale={w}:{h}:flags=bicubic'
        part=f'[{i}:v:0]setpts=PTS-STARTPTS,{crop},{zoom},setsar=1,format={"yuv420p" if pr.quality==2160 else "yuv444p"}'
        if full:part+=f',trim=end_frame={frames},settb=1/30,setpts=N,fps=30'
        parts.append(part+f'[v{i}]')
    if full:
        parts += [f'[v0][v1]xfade=transition=fade:duration=0.6:offset={u-.30:.6f},fps=30[ab]',
                  f'[ab][v2]xfade=transition=fade:duration=0.6:offset={2*u-.30:.6f},fps=30,trim=end_frame={dur*30},setpts=PTS-STARTPTS[all]']
        base='all'
    else: base='v0'
    if pr.brand.strip() or any(x.strip() for x in pr.texts):
        addfile(MEDIA/'shade.png')
        parts.extend([f'[{len(idxs)}:v]scale={w}:{h},format=rgba[wash]',
                      f'[{base}][wash]overlay=0:0:repeatlast=1:format=auto,format=yuv420p,ass=titres.ass:fontsdir=font[lay]'])
        base='lay'
    if not full:
        return ff0+parts_in+['-filter_complex',';'.join(parts),'-map',f'[{base}]','-frames:v','1','-c:v','png','-f','image2pipe','pipe:1']
    parts.append(f'[{base}]format=yuv420p,fade=t=in:st=0:d=.28,fade=t=out:st={dur-.45}:d=.42[vid]'.replace('d=.','d=0.'))
    tracks=[]
    def audio(file,vol,fadeout):
        idx=parts_in.count('-i')
        addfile(file)
        name='sound'+str(idx)
        parts.append(f'[{idx}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asetpts=PTS-STARTPTS,apad=whole_dur={dur},atrim=duration={dur},volume={vol},afade=t=in:st=0:d=0.08,afade=t=out:st={dur-fadeout}:d={fadeout}[{name}]')
        tracks.append('['+name+']')
    if pr.music!='Без музыки':
        music=MEDIA/'score.m4a' if pr.music=='Волны' else file_input(pr.music,AUDIOS)
        audio(music,0.20 if pr.voice else 0.86,1.45)
    if pr.voice:audio(file_input(pr.voice,AUDIOS),1,0.20)
    if tracks:parts.append(''.join(tracks)+f'amix=inputs={len(tracks)}:duration=longest:normalize=0,alimiter=limit=0.94:level=false:latency=1[sound]')
    argv=ff0+parts_in+['-filter_complex',';'.join(parts),'-map','[vid]']
    if tracks:argv+=['-map','[sound]','-c:a','aac','-b:a','192k','-ar','48000']
    argv+=['-map_metadata','-1','-t',str(dur),'-c:v','libx264','-threads','4','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart','-progress','pipe:1','-nostats','-n']
    return argv

def preview_png(ff,project,scene,thumb=324):
    with materials(project,scene) as wd:
        proc=subprocess.run(args(ff,project,scene,thumb),cwd=wd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=22,creationflags=win_hidden())
        if proc.returncode or not proc.stdout:
            raise ValueError('Не удалось создать кадр. '+proc.stderr.decode('utf-8','replace')[-450:])
        return proc.stdout

def export(ff,project,target:Path,update=lambda x:None,cancel=None):
    target=Path(target).expanduser().resolve()
    if target.suffix.lower()!='.mp4':raise ValueError('Нужно имя файла с расширением .mp4.')
    if target.exists():raise FileExistsError('Этот файл уже есть. Выберите новое имя.')
    target.parent.mkdir(parents=True,exist_ok=True)
    with materials(project) as wd,tempfile.TemporaryDirectory(prefix='.bro-',dir=target.parent) as td:
        partial=Path(td)/'result.mp4'
        cmd=args(ff,project)+[str(partial)]
        with (wd/'ff.log').open('wb') as log:
            proc=subprocess.Popen(cmd,cwd=wd,stdout=subprocess.PIPE,stderr=log,creationflags=win_hidden())
            try:
                for line in proc.stdout:
                    if cancel is not None and cancel.is_set():
                        raise InterruptedError('Сборка отменена.')
                    if line.startswith(b'frame='):
                        update(min(99,int(float(line[6:])*100/(30*project.seconds))))
                proc.wait()
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
                proc.stdout.close()
        if cancel is not None and cancel.is_set():raise InterruptedError('Сборка отменена.')
        if proc.returncode or not partial.exists() or partial.stat().st_size<1024:
            detail=(wd/'ff.log').read_text(encoding='utf8',errors='replace')
            raise RuntimeError('FFmpeg не собрал ролик. Проверьте исходные файлы.\n'+detail[:700])
        try:
            with target.open('xb') as dest:
                try:
                    with partial.open('rb') as src:shutil.copyfileobj(src,dest,1024*1024)
                except Exception:
                    dest.close();target.unlink(missing_ok=True);raise
        except FileExistsError:raise FileExistsError('Имя уже занято. Выберите другое.')
        update(100)
    return target
