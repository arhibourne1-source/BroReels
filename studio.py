"""BroReels • local desktop studio for three short scenes."""
import queue, threading, sys, os, subprocess, argparse
from datetime import datetime
from pathlib import Path
from engine import ROOT, Project, example, preview_png, export, find_ffmpeg, SHOTS, STYLES, DURATIONS, AUDIOS, PHOTOS, MOVIES, layout

BG='#0a1720'
PANEL='#132733'
DARK='#08141c'
CARD='#1a303d'
INK='#eef4f2'
MUTED='#a9c1cb'
ACCENT='#9fe4d1'
GOLD='#f2ca9b'
DIM='#36505c'
FONT='Segoe UI' if os.name=='nt' else 'DejaVu Sans'
EXAMPLES=['INTRO  /  Три сцены','OCEAN  /  Море','STORY  /  История']
PICK='Выбрать файл…'
IMGFILTER=' '.join('*'+ext for ext in sorted(PHOTOS|MOVIES))
AUDFILTER=' '.join('*'+ext for ext in sorted(AUDIOS))

def short(s,lim=19):
    t=Path(s).name
    return t if len(t)<=lim else t[:lim-5]+'…'+t[-4:]
def show_file(p):
    if os.name=='nt':os.startfile(str(p))
    else:subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(p)])

class Studio:
    def __init__(self,root,ff):
        self.root=root
        self.ff=ff
        self.q=queue.Queue()
        self.active=0
        self.seq=0
        self.plan=None
        self.painting=False
        self.busy=False
        self.last=None
        self.closing=False
        self.cancel=threading.Event()
        self.media=list(example().shots)
        self.music='Волны'
        self.voice=''
        self.fields=[]
        self.numbers=[]
        self.assets=[]
        self.panels=[]
        self.tag=tk.StringVar()
        root.title('BroReels 4K   /   Студия коротких видео')
        root.config(bg=BG)
        root.protocol('WM_DELETE_WINDOW',self.close)
        sh=root.winfo_screenheight()
        sw=root.winfo_screenwidth()
        self.small=(sh<800)
        H=632 if self.small else 724
        self.thumb=252 if self.small else 324
        W=890 if self.small else 968
        root.geometry(f'{W}x{H}+{max(0,(sw-W)//2)}+{max(0,(sh-H-38)//2)}')
        root.resizable(False,False)
        self.W=W
        self.H=H
        ts=ttk.Style()
        ts.theme_use('clam')
        ts.configure('TCombobox',fieldbackground=CARD,foreground=INK,arrowsize=14,arrowcolor=MUTED,
                     background=CARD,padding=(7,3,5,3),bordercolor=CARD,lightcolor=CARD,darkcolor=CARD)
        ts.map('TCombobox',fieldbackground=[('readonly',CARD)],foreground=[('readonly',INK)],
               selectbackground=[('readonly',CARD)],selectforeground=[('readonly',INK)],
               bordercolor=[('focus',ACCENT),('active',DIM)])
        root.option_add('*TCombobox*Listbox.background',CARD)
        root.option_add('*TCombobox*Listbox.foreground',INK)
        root.option_add('*TCombobox*Listbox.selectBackground',DIM)
        root.option_add('*TCombobox*Listbox.font',(FONT,-14))
        ts.configure('bar.Horizontal.TProgressbar',background=ACCENT,troughcolor=PANEL,
                      lightcolor=ACCENT,darkcolor=ACCENT,bordercolor=PANEL)
        margin=25
        px=self.thumb+margin+36
        editw=W-px-margin
        self.editw=editw
        mark=tk.Canvas(root,bg=BG,highlightthickness=0,width=42,height=39)
        mark.place(x=22,y=17)
        for n in range(3):
            mark.create_line(2,28-n*8,12,21-n*8,23,27-n*8,36,19-n*8,fill=ACCENT,width=2.5,smooth=True)
        self.label('BroReels',69,14,25,INK,True)
        self.label('КАДР  9:16',margin,H-59,11,MUTED,True)
        self.label('СТУДИЯ  /  01',201,25,10,MUTED,True)
        self.label('Сценарий',px,20,16,INK,True)
        self.presets=self.combo(EXAMPLES,px+editw-241,14,241,34,lambda:self.load(self.presets.current()))
        y0=64
        self.preview=tk.Label(root,bg=DARK,fg=MUTED,bd=0,font=(FONT,-15),text='Готовлю кадр…')
        self.preview.place(x=margin,y=y0,width=self.thumb,height=self.thumb*16//9)
        by=y0+self.thumb*16//9+13
        if self.small:self.label('Выберите номер сцены',margin,by,12,MUTED)
        self.ind=[]
        for i in range(3):
            self.ind.append(self.button(str(i+1),margin+self.thumb-122+i*42,H-65,37,34,lambda k=i:self.select(k),CARD,INK))
        self.label('Подпись',px,y0+5,13,MUTED)
        brand=tk.Entry(root,textvariable=self.tag,font=(FONT,-15),bg=CARD,fg=INK,relief='flat',insertbackground=ACCENT,bd=6)
        brand.place(x=px+80,y=y0,width=editw-254,height=33)
        self.style=self.combo(list(STYLES),px+editw-162,y0,162,33,self.redraw)
        sh=94 if self.small else 112
        for j in range(3):
            sy=y0+47+j*sh
            bar=tk.Frame(root,bg=DIM)
            bar.place(x=px,y=sy,width=editw,height=sh-9)
            self.panels.append(bar)
            tk.Frame(root,bg=PANEL).place(x=px+1,y=sy+1,width=editw-2,height=sh-11)
            self.numbers.append(self.button('0'+str(j+1),px+9,sy+10,40,30,lambda k=j:self.select(k),PANEL,MUTED))
            tx=tk.Text(root,font=(FONT,-15),relief='flat',bd=0,highlightthickness=0,bg=PANEL,fg=INK,
                       insertbackground=ACCENT,wrap='word',undo=True,spacing1=1,spacing3=0)
            tx.place(x=px+59,y=sy+12,width=editw-254,height=sh-30)
            tx.bind('<FocusIn>',lambda e,k=j:self.select(k))
            tx.bind('<<Modified>>',lambda e,k=j:self.text_change(k))
            tx.bind('<Tab>',lambda e,k=j:self.next_text(k))
            self.fields.append(tx)
            self.assets.append(self.button('Фон',px+editw-179,sy+12,166,32,lambda k=j:self.menu(k),CARD,INK))
            self.label('Фон сцены',px+editw-173,sy+49,11,MUTED,False,PANEL)
        y=y0+47+3*sh+4
        for caption,xx in [('Длительность',px),('Качество',px+132),('Музыка',px+266),('Запись голоса',px+414)]:
            self.label(caption,xx,y,12,MUTED)
        self.dur=self.combo([str(x)+' сек' for x in DURATIONS],px,y+22,121,34,self.redraw)
        self.quality=self.combo(['1080p','720p','2160p'],px+132,y+22,123,34,lambda:None)
        self.sound=self.button('Волны',px+266,y+22,136,34,self.audio,CARD,INK)
        self.mic=self.button('+ Добавить',px+414,y+22,editw-414,34,self.add_voice,CARD,INK)
        self.msg=self.label('',px,y+69,12,MUTED)
        self.msg.place_configure(width=editw)
        self.progress=ttk.Progressbar(root,maximum=100,style='bar.Horizontal.TProgressbar')
        self.progress.place(x=px,y=H-90,width=editw,height=4)
        self.reveal=self.button('Папка с видео',px,H-73,167,46,self.open_folder,PANEL,MUTED)
        self.save=self.button('Сохранить MP4   →',px+180,H-73,editw-180,46,self.launch,ACCENT,BG,16)
        self.tag.trace_add('write',lambda *a:self.redraw())
        self.load(0)
        root.after(60,self.tick)

    def label(self,text,x,y,sz,fg,bold=False,bg=BG):
        l=tk.Label(self.root,bg=bg,fg=fg,bd=0,anchor='w',text=text,font=(FONT,-sz,'bold' if bold else 'normal'))
        l.place(x=x,y=y)
        return l
    def combo(self,values,x,y,w,h,on):
        c=ttk.Combobox(self.root,state='readonly',values=values,font=(FONT,-14),takefocus=1)
        c.place(x=x,y=y,width=w,height=h)
        c.current(0)
        c.bind('<<ComboboxSelected>>',lambda e:on())
        return c
    def button(self,text,x,y,w,h,fn,bg,fg,sz=13):
        bt=tk.Button(self.root,text=text,command=fn,bd=0,relief='flat',bg=bg,fg=fg,
                     activebackground=GOLD,activeforeground=BG,cursor='hand2',font=(FONT,-sz,'bold'),
                     padx=3,pady=0,highlightthickness=0)
        bt.place(x=x,y=y,width=w,height=h)
        return bt
    def note(self,txt,bad=False):
        self.msg.config(text=txt,fg=GOLD if bad else MUTED)
    def next_text(self,k):
        self.fields[(k+1)%3].focus_set()
        return 'break'
    def load(self,n):
        if n<0:return
        pr=example(n)
        if hasattr(self,'prev') and self.snapshot().texts!=example(self.prev).texts:
            if not messagebox.askyesno('Сценарий','Заменить три текста, подпись и фоны выбранным примером?'):
                self.presets.current(self.prev)
                return
        self.prev=n
        self.media=pr.shots.copy()
        for i,tx in enumerate(self.fields):
            tx.delete('1.0','end')
            tx.insert('1.0',pr.texts[i])
            tx.edit_modified(False)
            self.assets[i].config(text=self.media[i]+'  ▾')
        self.presets.current(n)
        self.tag.set(pr.brand)
        self.style.set(pr.style)
        self.dur.set(str(pr.seconds)+' сек')
        self.select(0)
        self.note('Измените текст или выберите свой фон для каждой сцены.')
    def select(self,idx):
        self.active=idx
        for j in range(3):
            self.numbers[j].config(fg=ACCENT if idx==j else MUTED)
            self.panels[j].config(bg=ACCENT if idx==j else DIM)
            self.ind[j].config(bg=ACCENT if idx==j else CARD,fg=BG if idx==j else INK)
        self.redraw()
    def text_change(self,k):
        if self.fields[k].edit_modified():
            self.fields[k].edit_modified(False)
            self.redraw()
    def snapshot(self):
        return Project([t.get('1.0','end-1c').strip() for t in self.fields],self.media.copy(),self.tag.get().strip(),
                       self.style.get(),int(self.dur.get().split()[0]),self.music,self.voice,int(self.quality.get()[:-1]))
    def option(self,widget,values,callback):
        m=tk.Menu(self.root,tearoff=False,font=(FONT,-14),bg=CARD,fg=INK,activebackground=ACCENT,activeforeground=BG)
        for key in values:m.add_command(label=key,command=lambda val=key:callback(val))
        m.tk_popup(widget.winfo_rootx(),widget.winfo_rooty()+widget.winfo_height())
    def menu(self,k):
        self.select(k)
        def update(val):
            if val==PICK:
                val=filedialog.askopenfilename(title='Фон сцены',filetypes=[('Фото или видео',IMGFILTER)])
            if not val:return
            self.media[k]=val
            self.assets[k].config(text=short(val,16)+'  ▾')
            self.redraw()
        self.option(self.assets[k],[*SHOTS,PICK],update)
    def audio(self):
        def setmusic(val):
            if val==PICK:val=filedialog.askopenfilename(title='Музыка',filetypes=[('Звук',AUDFILTER)])
            if val:self.music=val;self.sound.config(text=short(val,13)+'  ▾')
        self.option(self.sound,['Волны','Без музыки',PICK],setmusic)
    def add_voice(self):
        def choose(val):
            if val=='Убрать запись':self.voice=''
            else:
                path=filedialog.askopenfilename(title='Выберите запись голоса',filetypes=[('Голос',AUDFILTER)])
                if path:self.voice=path
            self.mic.config(text=short(self.voice,14) if self.voice else '+ Добавить')
        if self.voice:self.option(self.mic,['Убрать запись',PICK],choose)
        else:choose(PICK)
    def redraw(self):
        self.seq+=1
        if self.plan:self.root.after_cancel(self.plan)
        self.plan=self.root.after(330,self.frame)
    def frame(self):
        self.plan=None
        if self.painting:
            self.plan=self.root.after(100,self.frame)
            return
        project=self.snapshot()
        idx=self.active
        serial=self.seq
        self.painting=True
        def work():
            try:self.q.put(('preview',serial,preview_png(self.ff,project,idx,self.thumb)))
            except Exception as ex:self.q.put(('preview_err',serial,str(ex)))
        threading.Thread(target=work,daemon=True).start()
    def open_folder(self):
        loc=self.last.parent if self.last else ROOT/'out'
        if loc.exists():show_file(loc)
        else:self.note('После первого экспорта здесь откроется папка с роликом.')
    def launch(self):
        if self.busy:
            self.cancel.set()
            self.note('Отменяю сборку…')
            return
        p=self.snapshot()
        try:
            for j,t in enumerate(p.texts):
                try:layout(t,p.style)
                except ValueError as ex:
                    self.select(j)
                    raise ValueError(f'Сцена {j+1}. {ex}') from ex
            folder=self.last.parent if self.last else ROOT/'out'
            folder.mkdir(exist_ok=True)
        except (ValueError,OSError) as ex:
            messagebox.showerror('Проверьте проект',str(ex))
            return
        file=filedialog.asksaveasfilename(title='Сохранить новый ролик',initialdir=str(folder),
             initialfile='Reels_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.mp4',
             defaultextension='.mp4',filetypes=[('MP4','*.mp4')])
        if not file:return
        path=Path(file)
        if path.exists():messagebox.showinfo('Файл уже есть','Чтобы сохранить исходник, выберите новое имя.');return
        self.write(p,path)
    def write(self,pr,path):
        self.busy=True
        self.cancel.clear()
        self.progress['value']=0
        self.save.config(text='Отменить сборку',bg=GOLD)
        self.note('Собираю MP4. Изменения после запуска войдут в следующий ролик.')
        def work():
            try:
                out=export(self.ff,pr,path,lambda n:self.q.put(('value',0,n)),self.cancel)
                self.q.put(('saved',0,out))
            except InterruptedError:self.q.put(('canceled',0,'Сборка отменена.'))
            except Exception as ex:self.q.put(('error',0,str(ex)))
        threading.Thread(target=work,daemon=True).start()
    def tick(self):
        while not self.q.empty():
            kind,seq,value=self.q.get()
            if kind.startswith('preview'):
                self.painting=False
                if seq!=self.seq:continue
                if kind=='preview_err':
                    self.preview.configure(image='',wraplength=self.thumb-35,text=value[:260])
                else:
                    self.photo=tk.PhotoImage(data=value,format='png')
                    self.preview.configure(image=self.photo,text='')
            elif kind=='value':
                self.progress['value']=value
                self.save.config(text=f'Отменить сборку   ·   {value}%')
            else:
                self.busy=False
                if self.closing:self.root.destroy();return
                self.save.config(text='Сохранить MP4   →',bg=ACCENT)
                if kind=='saved':
                    self.last=value
                    self.note('Готово. '+short(value,45))
                    self.reveal.config(fg=ACCENT)
                    if messagebox.askyesno('Ролик готов','Открыть готовый MP4?\n\n'+str(value)):
                        try:show_file(value)
                        except OSError:messagebox.showinfo('Ваш файл',str(value))
                elif kind=='error':
                    self.progress['value']=0
                    self.note('Сборка остановлена.',True)
                    messagebox.showerror('Проверьте файлы',value)
                else:self.progress['value']=0;self.note(value)
        self.root.after(75,self.tick)
    def close(self):
        if self.busy:
            if messagebox.askyesno('Идёт экспорт','Остановить сборку и закрыть окно?'):
                self.closing=True
                self.cancel.set()
        else:self.root.destroy()

def main():
    global tk,ttk,filedialog,messagebox
    ap=argparse.ArgumentParser(description='BroReels — локальная сборка роликов')
    ap.add_argument('--render',choices=['intro','ocean','story'])
    ap.add_argument('--out',type=Path)
    ap.add_argument('--ffmpeg')
    opt=ap.parse_args()
    ff=opt.ffmpeg or find_ffmpeg()
    if opt.render:
        if not ff:ap.error('Укажите путь через --ffmpeg')
        target=opt.out or ROOT/'out'/('Reels_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.mp4')
        n=['intro','ocean','story'].index(opt.render)
        print(export(ff,example(n),target,lambda x:print(f'\r{x:3}%',end=' ',flush=True)))
        return
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    root=tk.Tk()
    root.withdraw()
    if not ff:
        messagebox.showinfo('BroReels','Укажите ffmpeg.exe из папки Montage → app → tools → ffmpeg-… → bin.')
        ff=filedialog.askopenfilename(title='Выберите ffmpeg.exe',filetypes=[('FFmpeg','ffmpeg.exe'),('Все файлы','*')])
        if not ff:root.destroy();return
    app=Studio(root,ff)
    root.deiconify()
    root.mainloop()

if __name__=='__main__':
    main()
