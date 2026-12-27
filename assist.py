"""CoffeePanel 1.11. Per-connection dose and first-pour state. No BLE writes here."""
from collections import deque
import time

MIN_PROMPT,MAX_PROMPT=12.0,20.0

class Dialog:
    """Short-lived Rainmeter prompt. Bind responses to the displayed sample."""
    last_token=0
    def __init__(self, weight, bean, measured):
        # Consecutive readings may share one clock tick on Windows.
        Dialog.last_token=max(Dialog.last_token+1,time.monotonic_ns())
        self.token=str(Dialog.last_token)
        self.tenths=round((weight if measured else (bean or 15))*10)
        self.measured=measured
        self.answer=None
    def fields(self):
        return f" {self.token} {self.tenths} {int(self.measured)}"
    def reply(self,cmd):
        fields=cmd.split(':')
        if len(fields)!=3 or fields[1]!=self.token:return
        action,_,raw=fields
        if action in ('bean','ignore'):self.answer=action
        elif action=='ok' and raw.isdigit() and len(raw)<=4 and 1<=int(raw)<=2000:
            kind='scale' if self.measured and int(raw)==self.tenths else 'manual'
            self.answer=f'{kind} {int(raw)/10}'
    def result(self):return self.answer
    def close(self):self.answer=None

class Assist:
    def __init__(self, factory=Dialog):
        self.factory=factory
        self.dialog=None
        self.bean=None
        self.samples=deque(maxlen=40)
        self.early=deque(maxlen=40)
        self.eligible=False
        self.high_since=None
        self.dose=self.source=''
        self.phase=''
        self.note=''
        self.last=0
        self.mode='-'
        self.until=0
        self.delta=0
    def dismiss(self):
        if self.dialog:
            self.dialog.close()
            self.dialog=None
    def cancel(self, note=''):
        self.dismiss()
        self.phase=''
        self.dose=self.source=''
        self.early.clear()
        self.samples.clear()
        self.high_since=None
        self.eligible=False
        self.note=note
        self.delta=0
    def stable(self,t,span=.8):
        points=[w for at,w in self.samples if t-at<=span+.22]
        return (len(points)>=4 and t-self.samples[0][0]>=span and
                max(points)-min(points)<=.21)
    def retry_dose(self,t,w):
        # Only a zero-qualified prompt can resume watching for more powder.
        # The old token and any previous manual edits must never be accepted.
        resume=self.auto_prompt and t<=self.until and w>=-2
        self.cancel('' if resume or t>self.until else 'moved')
        self.eligible=resume
        if resume:self.samples.append((t,w))

    def show(self,t,w):
        measured=0.5<=w<=40
        self.dismiss()
        self.auto_prompt=self.eligible and MIN_PROMPT<=w<=MAX_PROMPT
        self.eligible=False
        self.ref=w
        self.measured=measured
        self.until=t+75
        try:
            self.dialog=self.factory(w,self.bean,measured)
            self.note='confirm'
        except OSError:self.note='uierror'
    def sample(self,t,w,m):
        if self.last and t-self.last>1 and self.mode=='C':
            self.cancel('interrupted' if self.phase else '')
        self.mode=m
        self.last=t
        self.weight=w
        if m!='C':
            self.dismiss()
            if m=='R' and self.phase in ('armed','trigger','starting'):
                self.phase='record'
            elif self.phase!='record' or m not in ('R','S'):
                self.cancel()
            self.note=''
            return
        if self.phase=='record':
            self.cancel()
            self.bean=None
        self.samples.append((t,w))
        if self.dialog:
            if abs(w-self.ref)>.25 or t>self.until:
                self.retry_dose(t,w)
            return
        if not self.phase:
            if abs(w)<=.2 and self.stable(t,.45):self.eligible=True
            if w<=MAX_PROMPT+.5:
                self.high_since=None
            elif self.high_since is None:
                self.high_since=t
            if w< -2 or (self.high_since is not None and t-self.high_since>=.5):
                self.eligible=False
            if self.eligible and MIN_PROMPT<=w<=MAX_PROMPT and self.stable(t):
                self.show(t,w)
            return
        if t>self.until:
            self.cancel('timeout')
            return
        if self.phase=='zero':
            if abs(w)<=.15 and self.stable(t,.5):
                self.phase='armed'
                self.until=t+180
                self.samples.clear()
            return
        if self.phase in ('armed','trigger'):
            if w< -1 or (self.phase=='trigger' and len(self.samples)>1 and w<self.samples[-2][1]-.25) or (len(self.samples)>1 and w-self.samples[-2][1]>max(6,45*(t-self.samples[-2][0]))):
                self.cancel('moved')
                return
            if w<=.2:
                self.early.clear()
                self.samples.clear()
                self.samples.append((t,w))
                self.phase='armed'
            elif self.phase=='armed':
                points=[(x,y) for x,y in self.samples if t-x<=.7]
                if len(points)>=4 and w>=.8 and t-points[0][0]>=.2 and w-points[0][1]>=.6:
                    steps=[b[1]-a[1] for a,b in zip(points,points[1:])]
                    if (sum(x>.04 for x in steps)>=3 and min(steps)>=-.11
                            and max(steps)<.75*(w-points[0][1]) and w>=points[-2][1]):
                        self.phase='trigger'
    def cache(self,t,w,flow):
        if self.phase in ('armed','trigger','starting'):
            self.early.append((t,int(time.time()*1000),w,flow))
    def fields(self):
        return [self.dose,self.source,self.bean if self.bean is not None else '']
    def prelude(self,writer,t):
        if self.early and self.phase=='record':
            self.delta=max(0,t-self.early[0][0])
            for at,ms,w,f in self.early:
                writer.writerow([ms,round(at-self.early[0][0],3),w,round(f,2),'C',*self.fields()])
        self.early.clear()
    def action(self,cmd,t):
        if cmd=='X':
            if self.mode=='C':self.cancel('cancelled')
            return ''
        if cmd in ('R','S','C','T'):
            if self.mode=='C':
                if cmd=='R' and self.phase in ('armed','trigger'):
                    self.phase='starting'
                    self.until=t+2
                else:self.cancel()
            return cmd
        if self.mode!='C':return ''
        if t-self.last>.55:
            if self.dialog or self.phase:self.cancel('interrupted')
            return ''
        if self.phase and t>self.until:
            self.cancel('timeout')
            return ''
        if cmd=='D' and not self.phase:
            if self.dialog:return ''
            if self.stable(t,.45):self.show(t,self.weight)
            else:self.note='unstable'
            return ''
        if self.dialog:
            if ':' in cmd:self.dialog.reply(cmd)
            result=self.dialog.result()
            if result is None:return ''
            self.dialog=None
            self.note=''
            if result=='ignore':return ''
            if not self.stable(t,.45) or abs(self.weight-self.ref)>.25 or t>self.until:
                self.retry_dose(t,self.weight)
                return ''
            if result=='bean' and self.measured:
                self.bean=self.ref
                self.note='beans'
                return ''
            try:
                kind,raw=result.split()
                value=float(raw)
                if kind not in ('manual','scale') or not 0<value<=200:return ''
                if kind=='scale' and (not self.measured or abs(value-self.ref)>.05):return ''
            except ValueError:return ''
            self.dose=value
            self.source=kind
            self.phase='zero'
            self.samples.clear()
            self.until=t+3
            return 'T'
        if self.phase=='trigger':
            self.phase='starting'
            self.until=t+2
            return 'R'
        return ''
