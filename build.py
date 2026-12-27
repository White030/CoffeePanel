from pathlib import Path
import sys
tool=Path(sys.argv[1])
py=Path(sys.executable).with_name('pythonw.exe')
root=Path('CoffeePanel')
header=f'''[Rainmeter]
Update=200
AccurateText=1
DynamicWindowSize=1
MouseLeaveAction=[!CommandMeasure Bridge "DragEnd()"]
BackgroundMode=2
SolidColor=0,0,0,0
DefaultKeepOnScreen=0
OnRefreshAction=[!KeepOnScreen 0][!SetAnchor 0 0][!CommandMeasure Bridge "Mount()"]["{py}" "{tool / 'bridge.py'}" "#@#."]
[Metadata]
Name=CoffeePanel
Version=1.17
Information=Felicita | Coffee Lab

[Variables]
scan=正在找秤
link=正在连接
live=已连接
busy=等待秤响应
off=已断开
retry=蓝牙重试中
many=发现多台秤
dead=点击重试
disk=记录写入失败
failed=指令未确认
running=计时中
paused=已暂停
ready=已归零
connect=连接
disconnect=断开
resume=继续
start=开始
hint=等待秤开机
peak=峰值
stopfirst=请先暂停
confirm=请确认粉量
beans=已记豆重
zero=等待零点稳定
armed=等待注水
starting=正在启表
unstable=请放稳后重试
moved=秤重变化，请重试
timeout=已超时，请重试
interrupted=数据中断，请重试
cancelled=已取消
uierror=提示未打开
moveDown=下移
moveUp=上移
emptyValue=—
MainX=0
MainY=0
BodyOn=0
EditorX=0
MiniX=0
RulerTop=0
alignLeft=靠左
alignRight=靠右
netdose=请核对净重
beansOnly=只记豆重
usual=使用 15 g
dose=粉量
cancel=取消
resetfirst=请先重置计时
rvHistory=历史复盘
rvClose=回到最近
rvBlank=暂无有效注水记录
rvBusy=正在读取记录
rvCup=第 %d / %d 杯
rvFlow=流速 g/s   ·   起始至 %02d:%02d
rvStats=%.1f g 粉   /   %.1f g 水   /   1 : %.1f
rvWater=%.1f g 水
rvChange=第 %d 段前后半程 %.1f → %.1f g/s
rvSteady=第 %d 段水流较稳，可试着复现这段手感
rvEven=保持壶嘴高度，比较下杯的流速变化
rvNoise=第 %d 段有重量突变，局部流速仅供参考
rvWait=第 %d 段后停水最长，约 %.1f 秒
rvBaseline=下杯用相同粉量，对比注水时长
[ReviewBuilder]
Measure=Plugin
Plugin=RunCommand
Program={sys.executable}
Parameter=-B "{tool / 'review.py'}" "#@#."
State=Hide
UpdateDivider=-1
FinishAction=[!CommandMeasure Bridge "ReviewReady()"]

[Bridge]
Measure=Script
ScriptFile=#@#panel.lua

[Base]
Meter=String
FontFace=Inter
FontSize=12
FontColor=255,255,255
AntiAlias=1
StringAlign=LeftCenter
UpdateDivider=-1

[Body]
Group=Details
Hidden=1
'''
def meter(name,x,y,txt,size=12,color='FFFFFFFF',face='Inter',align='Left',body=True,extra=''):
 global header
 header+=f'''
[{name}]
Meter=String
MeterStyle=Base{("|Body" if body else "")}
X={x}
Y={y}
StringAlign={align}Center
FontFace={face}
FontSize={size}
FontColor={color}
Text={txt}
{extra}
'''
def shape(name,expr,body=True):
 global header
 header+=f'''
[{name}]
Meter=Shape
{("MeterStyle=Body" if body else "")}
Shape={expr}
'''
cn='Microsoft YaHei UI'
dim='FFFFFFAA'
# Keep desktop pixels between the independent surfaces fully transparent.
shape('HeaderBack','Rectangle 0,0,600,48 | Fill Color 0,0,0,150 | StrokeWidth 0',False)
shape('ReadingBack','Rectangle 0,48,600,212 | Fill Color 0,0,0,150 | StrokeWidth 0')
shape('Dot','Ellipse 19,24,4 | Fill Color FFFFFFAA | StrokeWidth 0',False)
meter('Title',34,24,'FELICITA',15,body=False)
meter('Status',145,24,'正在找秤',11,dim,cn,body=False)
meter('Charge',475,24,'',11,dim,align='Right',body=False)
def button(key,x,y,w,h,label,cmd,body=True):
 global header
 header+=f'''
[{key}Bg]
Meter=Shape
{("MeterStyle=Body" if body else "")}
X={x}
Y={y}
Shape=Rectangle 0,0,{w},{h},3 | Fill Color FFFFFF12 | StrokeWidth 0
'''
 meter(key,x+w//2,y+h//2,label,11,'FFFFFFFF',cn,'Center',body, f'''W={w}
H={h}
SolidColor=0,0,0,1
MouseOverAction=[!SetOption {key} SolidColor "255,255,255,35"][!UpdateMeter {key}][!Redraw]
MouseLeaveAction=[!SetOption {key} SolidColor "0,0,0,1"][!UpdateMeter {key}][!Redraw]
LeftMouseUpAction=[!CommandMeasure Bridge "Press('{cmd}')"]''')
button('Link',502,7,86,34,'断开','link',False)
shape('Rule','Line 14,48,586,48 | StrokeWidth 1 | Stroke Color FFFFFF38')
for key,x,label in [('Weight',16,'重量  /  g'),('Time',242,'计时  /  分:秒'),('Flow',443,'流速  /  g/s')]:
 meter(key+'Label',x,68,label,10,dim,cn)
 meter(key,x,102,'--',27)
shape('Axis','Line 16,180,584,180 | StrokeWidth 1 | Stroke Color FFFFFF40')
shape('Graph','Path Curve | StrokeWidth 1.6 | Stroke Color FFFFFFDD | Fill Color 00000000')
header+='Curve=16,180 | LineTo 584,180\n'
meter('Past',16,194,'流速 · 最近 60 秒',10,dim,cn)
meter('Peak',584,194,'',10,dim,cn,'Right')
for i,(n,label,cmd) in enumerate([('Tare','归零','T'),('Start','开始','R'),('Pause','暂停','S'),('Reset','重置计时','C')]):
 button(n,12+146*i,212,138,36,label,cmd)
shape('Foot','Rectangle 0,256,600,4 | Fill Color 00000001 | StrokeWidth 0')
shape('Compact','Rectangle 0,47,600,1 | Fill Color 00000001 | StrokeWidth 0',False)
# Powder confirmation, same width as the scale, with a 13 px desktop gap.
gap=13
top=0
def prompt_shape(key,items,group='Prompt'):
    global header
    shape(key,items[0],False)
    header+=f'Group={group}\nHidden=1\nUpdateDivider=-1\n'
    for i,item in enumerate(items[1:],2):
        header+=f'Shape{i}={item}\n'
prompt_shape('DoseBack',[f'Rectangle 0,{top},600,172 | Fill Color 0,0,0,150 | StrokeWidth 0'])
ticks=[]
for i in range(-27,28):
    x=300+i*10
    opacity=int(92*min(1,(29-abs(i))/7))
    ticks.append(f'Line {x},{top+101-6},{x},{top+101} | StrokeWidth 1 | Stroke Color 255,255,255,{opacity}')
for x1,x2,a in [(16,159,60),(171,347,60),(359,584,185)]:
    ticks.append(f'Line {x1},{top+120},{x2},{top+120} | StrokeWidth 1 | Stroke Color 255,255,255,{a}')
prompt_shape('DoseScale',ticks)
# Major marks move past the fixed index. Small hit zones use native Rainmeter
# mouse events so there is no mouse polling or separate helper process.
prompt_shape('Major',[f'Line {x},{top+89},{x},{top+101} | StrokeWidth 1 | Stroke Color FFFFFFB0' for x in range(50,551,50)])
prompt_shape('IndexMark',[f'Line 300,{top+82},300,{top+101} | StrokeWidth 2 | Stroke Color FFFFFFFF'])

def prompt(key,x,w,h,txt,size=11,cmd=None,face=cn,align="Center",tint="FFFFFFFF",group="Prompt"):
    extra=f"Group={group}\nHidden=1\nW={w}\nH={h}"
    if cmd:
        extra+=f"""
SolidColor=0,0,0,1
MouseOverAction=[!SetOption {key} SolidColor "255,255,255,28"][!UpdateMeter {key}][!Redraw]
MouseLeaveAction=[!SetOption {key} SolidColor "0,0,0,1"][!UpdateMeter {key}][!Redraw]
LeftMouseUpAction=[!CommandMeasure Bridge "Answer('{cmd}')"]"""
    if cmd in ('ok','bean','ignore'):
        extra=extra.replace("Answer(","ReleaseAnswer(")
        extra+=f"""\nLeftMouseDownAction=[!CommandMeasure Bridge "ArmAnswer('{cmd}')"]"""
    if key in ("DoseValue","MiniValue"):
        extra+="""
SolidColor=0,0,0,1
MouseScrollUpAction=[!CommandMeasure Bridge "Answer('plus')"]
MouseScrollDownAction=[!CommandMeasure Bridge "Answer('minus')"]
ToolTipText=滚轮微调，每格 0.1 g"""
    meter(key,x,0,txt,size,tint,face,align,False,extra)
prompt('DoseTitle',17,117,28,'本杯粉量',12,align='Left')
prompt('DoseHint',513,200,24,'请核对净重',10,align='Right',tint='FFFFFFBB')
prompt('DoseMinus',46,58,42,'−',18,'minus',face='Segoe UI')
prompt('DoseValue',300,284,48,'15.0 g',27,face='Inter')
prompt('DosePlus',554,58,42,'+',18,'plus',face='Segoe UI')
prompt('DoseIgnore',88,144,42,'忽略',11,'ignore',tint='FFFFFFCC')
prompt('DoseBean',259,176,42,'只记豆重',11,'bean')
prompt('DoseAccept',471,224,42,'确认并归零',11,'ok')

def size_icon(key,cx,cy,group,expand):
    ink="FFFFFF99"
    global header
    lines=[]
    for sign in (-1,1):
        x,y=cx+sign*2,top+cy-sign*2
        dx,dy=sign*6,-sign*6
        if expand:
            x,y=x+dx,y+dy
            dx,dy=-dx,-dy
        for u,v in [(dx,dy),(dx,0),(0,dy)]:
            lines.append(f'Line {x},{y},{x+u},{y+v} | StrokeWidth 1.6 | Stroke Color {ink} | StrokeStartCap Round | StrokeEndCap Round')
    prompt_shape(key+'Icon',lines,group)
    if expand:
        header+='X=#MiniX#\nDynamicVariables=1\n'
size_icon('DoseSize',554,22,'Prompt',False)
prompt('DoseSize',554,60,30,'',10,'layout')
header+='ToolTipText=缩小\n'



# Guard the area around the ruler. A drag must never release onto a command.
for key,x,y,w,h in [('Above',0,74,600,7),('Below',0,112,600,8),('Before',0,81,25,31),('After',575,81,25,31)]:
    header+=f"""
[Guard{key}]
Meter=Image
X={x}
Y=(#RulerTop#+{y-74})
DynamicVariables=1
W={w}
H={h}
Group=Prompt
Hidden=1
SolidColor=0,0,0,1
MouseOverAction=[!CommandMeasure Bridge "DragEnd()"]
UpdateDivider=-1
"""
for i in range(55):
    header+=f"""
[Step{i}]
Meter=Image
Group=Prompt
Hidden=1
X={25+i*10}
Y=(#RulerTop#+7)
DynamicVariables=1
W=10
H=31
SolidColor=0,0,0,1
UpdateDivider=-1
MouseActionCursorName=SIZE_WE
LeftMouseDownAction=[!CommandMeasure Bridge "DragStart({i})"]
MouseOverAction=[!CommandMeasure Bridge "DragTo({i})"]
LeftMouseUpAction=[!CommandMeasure Bridge "DragEnd({i})"]
MouseScrollUpAction=[!CommandMeasure Bridge "Answer('plus')"]
MouseScrollDownAction=[!CommandMeasure Bridge "Answer('minus')"]
"""

# A: 294 px tile in either column, 12 px free between columns.
def mini(key,x,*args,**kwargs):
    global header
    prompt('Mini'+key,f'(#MiniX#+{x})',*args,**kwargs,group='Small')
    header+='DynamicVariables=1\n'
prompt_shape('MiniBack',[
    f'Rectangle 0,{top},294,144 | Fill Color 0,0,0,150 | StrokeWidth 0',
    f'Ellipse 57,{top+62},17 | Fill Color 00000000 | StrokeWidth 1 | Stroke Color FFFFFF52',
    f'Ellipse 237,{top+62},17 | Fill Color 00000000 | StrokeWidth 1 | Stroke Color FFFFFF52',
    f'Rectangle 74,{top+96},86,36,3 | Fill Color FFFFFF19 | StrokeWidth 0',
    f'Rectangle 166,{top+96},118,36,3 | Fill Color E5ECEE | StrokeWidth 0',
],group='Small')
header+='X=#MiniX#\nDynamicVariables=1\n'
prompt_shape('MiniSideIcon',[
    f'Line {x},{top+20+y},{u},{top+20+v} | StrokeWidth 1.6 | Stroke Color FFFFFF99 | StrokeStartCap Round | StrokeEndCap Round'
    for x,y,u,v in [(42,-8,42,8),(26,0,38,0),(33,-5,38,0),(33,5,38,0)]
],group='Small')
header+='X=#MiniX#\nDynamicVariables=1\n'
mini('Side',34,56,30,'',10,'side')
header+='ToolTipText=靠右\n'

mini('Title',147,148,28,'本杯粉量',11)
size_icon('MiniSize',260,20,'Small',True)
mini('Size',260,56,30,'',10,'layout')
header+='ToolTipText=展开\n'
mini('Minus',57,40,40,'−',17,'minus',face='Segoe UI')
mini('Plus',237,40,40,'+',17,'plus',face='Segoe UI')
mini('Value',147,136,46,'15.0 g',25,face='Inter')
mini('Ignore',39,58,36,'忽略',11,'ignore',tint='FFFFFFCC')
mini('Bean',117,86,36,'只记豆重',11,'bean')
mini('Accept',225,118,36,'确认并归零',11,'ok',tint='161F25FF')
# Display-only modules. The dose prompt stays independent of readout visibility.
cards=[('Dose','本杯粉量'),('Ratio','实时粉水比'),('Pour','实时分段'),('Review','冲煮复盘')]
# Quiet four-tile button beside the battery.
shape('ModuleIcon','Rectangle 398,16,6,6,1 | StrokeWidth 1.4 | Stroke Color FFFFFF99 | Fill Color 00000000',False)
for i,(x,y) in enumerate([(408,16),(398,26),(408,26)],2):
    header+=f'Shape{i}=Rectangle {x},{y},6,6,1 | StrokeWidth 1.4 | Stroke Color FFFFFF99 | Fill Color 00000000\n'
meter('Modules',406,24,'',11,align='Center',body=False,extra="""W=38
H=34
ToolTipText=模块管理
SolidColor=0,0,0,1
MouseOverAction=[!SetOption Modules SolidColor "255,255,255,25"][!UpdateMeter Modules][!Redraw]
MouseLeaveAction=[!SetOption Modules SolidColor "0,0,0,1"][!UpdateMeter Modules][!Redraw]
LeftMouseUpAction=[!CommandMeasure Bridge "Edit('toggle')"]""")

def surface(key,group,width,height):
    prompt_shape(key,[f'Rectangle 0,0,{width},{height} | Fill Color 0,0,0,150 | StrokeWidth 0'],group)
def edit_item(key,x,w,text,cmd='',align="Center",size=11,tint='FFFFFFFF',tip=''):
    extra=f"Group=Editor\nHidden=1\nW={w}\nH=32"
    if cmd:
        extra+=f"""
SolidColor=255,255,255,10
ToolTipText={tip or text}
MouseOverAction=[!SetOption {key} FontColor "255,255,255,255"][!UpdateMeter {key}][!Redraw]
MouseLeaveAction=[!CommandMeasure Bridge "Paint('{key}')"]
LeftMouseUpAction=[!CommandMeasure Bridge "Edit('{cmd}')"]"""
    meter(key,x,0,text,size,tint,cn,align,False,extra)
surface('EditBack','Editor',294,50+len(cards)*40)
header += '\n[Dose]\nMeter=String\nMeterStyle=Base\nGroup=Editor\nHidden=1\nX=175\nY=0\nStringAlign=CenterCenter\nFontFace=Microsoft YaHei UI\nFontSize=11\nFontColor=FFFFFFFF\nText=粉量\nW=78\nH=32\nSolidColor=255,255,255,18\nToolTipText=确认粉量后归零，首次注水自动开始计时\nMouseOverAction=[!SetOption Dose SolidColor "255,255,255,36"][!UpdateMeter Dose][!Redraw]\nMouseLeaveAction=[!SetOption Dose SolidColor "255,255,255,18"][!UpdateMeter Dose][!Redraw]\nLeftMouseUpAction=[!CommandMeasure Bridge "Press(\'dose\')"]\n'
edit_item('EditTitle',16,115,'模块管理',align='Left',size=12)
edit_item('EditDone',254,56,'完成','toggle')
for key,label in cards:
    prompt_shape(key+'Check',['Rectangle 0,0,16,16,2 | Fill Color 00000000 | StrokeWidth 1 | Stroke Color FFFFFF99'],'Editor')
    header+='X=17\n'
    edit_item(key+'Name',46,182,label,key+'.check',align='Left',tip='显示或隐藏'+label)
    edit_item(key+'Box',24,38,'',key+'.check',tip='显示或隐藏'+label)
    edit_item(key+'More',255,50,'•••',key+'.more',size=10,tip='显示方式与布局')
    for code,txt,x,w,tip in [('L','靠左',59,83,''),('R','靠右',147,83,''),('W','整行',235,83,''),('pin','始终显示',91,148,'没有本杯数据时也保留卡片'),('order','上移',225,103,'调整顺序')]:
        edit_item(key+code,x,w,txt,key+'.'+code,size=10,tip=tip)
    group='Tile'+key
    surface(group+'Back',group,294,68)
    if key=='Review':
        def review_item(key,text='',cmd='',tip='',size=11,face=cn,tint='FFFFFFFF'):
            extra='Group=TileReview\nHidden=1\nW=40\nH=26\nClipString=1'
            if tip:extra+='\nToolTipText='+tip
            if cmd:
                extra+=f"""
SolidColor=255,255,255,15
MouseOverAction=[!SetOption RV{key} SolidColor "255,255,255,35"][!UpdateMeter RV{key}][!Redraw]
MouseLeaveAction=[!SetOption RV{key} SolidColor "255,255,255,15"][!UpdateMeter RV{key}][!Redraw]
LeftMouseUpAction=[!CommandMeasure Bridge "Review('{cmd}')"]"""
            meter('RV'+key,0,0,text,size,tint,face,'Center',False,extra)
        review_item('Title','冲煮复盘',size=12)
        review_item('Stamp',size=10,tint='FFFFFFBB')
        review_item('History','历史复盘','history','展开日期、杯次、流速曲线与练习建议',10)
        review_item('Summary',size=11)
        for j,title in enumerate(['段','注水 g','累计 g','用时 s','均速 g/s','停水 s']):
            review_item('H'+str(j),title,size=10,tint='FFFFFFAA')
            for i in range(4):
                review_item('D'+str(i)+str(j),face='Inter',size=12)
        review_item('Prev','‹','prev','上一页分段',14,'Segoe UI')
        review_item('Page',size=10,face='Inter')
        review_item('Next','›','next','下一页分段',14,'Segoe UI')
        for key,cmd,tip in [('Day','day','有记录的日期'),('Cup','cup','当天杯次')]:
            review_item(key,size=10)
            review_item(key+'Back','‹',cmd+'back','上一项 · '+tip,14,'Segoe UI')
            review_item(key+'Next','›',cmd+'next','下一项 · '+tip,14,'Segoe UI')
        review_item('GraphTitle',size=10,tint='FFFFFFBB')
        prompt_shape('RVCurve',['Path Trace | StrokeWidth 1.5 | Stroke Color FFFFFFDD | Fill Color 00000000'],group)
        header+='Trace=0,0 | LineTo 1,0\n'
        for j in range(3):review_item('Tip'+str(j),size=10,tint='FFFFFFE5')
        continue

    if key=='Pour':
        for suffix,title in [('Stage','当前段'),('Water','本段注水'),('Wait','停水时间')]:
            prompt(group+suffix+'Label',0,86,22,title,10,tint='FFFFFFBB',group=group)
            prompt(group+suffix,0,86,32,'—',17,face='Inter',group=group)
        continue
    prompt(group+'Label',0,100,36,label,11,tint='FFFFFFBB',group=group)
    prompt(group+'Value',0,146,44,'—',20,face='Inter',group=group)
# Only the main column and editor need horizontal offsets. Confirmation
# meters are hidden while editing and the readout cards move in Lua.
import re
def offset_blocks(text):
    chunks=re.split(r'(?m)(?=^\[\w+\]$)',text)
    main=False
    for i,block in enumerate(chunks):
        name=block.splitlines()[0] if block else ''
        if name=='[HeaderBack]':main=True
        if name=='[DoseBack]':main=False
        key='EditorX' if 'Group=Editor\n' in block else 'MainX' if main or name in ('[ModuleIcon]','[Modules]') else None
        if not key:continue
        x=re.search(r'(?m)^X=(\d+)$',block)
        value=x[1] if x else '0'
        block=re.sub(r'(?m)^X=\d+\n','',block)
        if key=='MainX':
            y=re.search(r'(?m)^Y=(\d+)$',block)
            local_y=y[1] if y else '0'
            block=re.sub(r'(?m)^Y=\d+\n','',block)
            factor='*#BodyOn#' if 'Body' in block else ''
            block=block.rstrip()+f'\nY=((#MainY#+{local_y}){factor})\n'
        chunks[i]=block.rstrip()+f'\nX=(#{key}#+{value})\nDynamicVariables=1\n\n'
    return ''.join(chunks)
header=offset_blocks(header)
(root/'CoffeePanel.ini').write_text(header,encoding='utf-16')
