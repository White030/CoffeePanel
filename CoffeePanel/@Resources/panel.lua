local root, state, mode, expanded, last, stamp, graph, cache, live, pending
local small,right
local function file(name,value)
 local f=io.open(root..name,"w")
 if f then f:write(value);f:close() end
end
local function var(k) return SKIN:GetVariable(k) or k end
local function put(k,v)
 if cache[k]~=v then
  SKIN:Bang("!SetOption",k,"Text",v)
  SKIN:Bang("!UpdateMeter",k)
  cache[k]=v
 end
end
local editing=false
local order={"Dose","Ratio","Pour","Review"}
local opts={Review={show="auto",pos="W",side="L"},Pour={show="off",pos="W",side="L"},Dose={show="auto"},Ratio={show="off",pos="L",side="L"}}
local modes={off=true,auto=true,pin=true}
local function restore(legacy)
 local d=opts.Dose
 d.side=legacy:sub(2,2)=="L" and "L" or "R"
 d.pos=legacy:sub(1,1)=="A" and d.side or "W"
 opts.Ratio.pos=d.side=="R" and "L" or "R"
 opts.Ratio.side=opts.Ratio.pos
 local f=io.open(root.."modules.cfg","r")
 if not f then return end
 local loaded,seen={},{}
 for line in f:lines() do
  local pin=line:match("^pinned=(%a+)$")
  if pin and opts[pin] then opts[pin].pinned=true end
  local key,show,pos,side=line:match("^(%a+) (%a+) ([LRW]) ([LR])$")
  if key and opts[key] and modes[show] and not seen[key] then
   seen[key]=true
   table.insert(loaded,key)
   opts[key]={show=show,pos=pos,side=pos=="W" and side or pos}
  end
 end
 f:close()
 for _,key in ipairs(order) do if not seen[key] then table.insert(loaded,key) end end
 order=loaded
end
local function save()
 local lines={}
 for i,key in ipairs(order) do
  local o=opts[key]
  lines[i]=key.." "..o.show.." "..o.pos.." "..o.side..(o.pinned and "\npinned="..key or "")
 end
 file("modules.cfg",table.concat(lines,"\n"))
 file("dose-layout.txt",(opts.Dose.pos=="W" and "D" or "A")..opts.Dose.side)
end
local function position(key,pos)
 local o=opts[key]
 o.pos=pos
 if pos~="W" then
  o.side=pos
  for i,name in ipairs(order) do
   if name==key then
    -- Resolve same-column requests by giving the last click priority.
    for _,other in ipairs({order[i-1] or "",order[i+1] or ""}) do
     local peer=opts[other]
     if peer and peer.pos==pos and peer.show~="off" and o.show~="off" then
      peer.pos=pos=="L" and "R" or "L"
      peer.side=peer.pos
      break
     end
    end
    break
   end
  end
 end
end
-- The saved Rainmeter position is the header origin. Only the anchor
-- (space reserved above/to the left of the header) changes on reflow.
local span=307
local base,rise,edge=0,0,"down"
local mounted,attached,lastX,lastY,settled,legacy
local function num(k) return tonumber(SKIN:GetVariable(k)) end
local function originXY()
 return (num("CURRENTCONFIGX") or 0)+base,(num("CURRENTCONFIGY") or 0)+rise
end
local function monitors()
 local list={}
 local i=1
 while true do
  local suffix="@"..i
  local x=num("WORKAREAX"..suffix)
  if not x then break end
  local y=num("WORKAREAY"..suffix)
  local w=num("WORKAREAWIDTH"..suffix)
  local h=num("WORKAREAHEIGHT"..suffix)
  if y and w and h and w>0 and h>0 then
   list[#list+1]={x,y,x+w,y+h}
  end
  i=i+1
 end
 if #list==0 then
  local x,y=num("WORKAREAX"),num("WORKAREAY")
  list[1]={x,y,x+num("WORKAREAWIDTH"),y+num("WORKAREAHEIGHT")}
 end
 return list
end
local function clamp(v,a,b) return math.max(a,math.min(v,b)) end
local function areaFor(x,y,list)
 local best,score,dist
 for _,a in ipairs(list) do
  local dx=math.max(0,math.min(x+600,a[3])-math.max(x,a[1]))
  local dy=math.max(0,math.min(y+48,a[4])-math.max(y,a[2]))
  local d=(x+300-clamp(x+300,a[1],a[3]))^2+(y+24-clamp(y+24,a[2],a[4]))^2
  if not best or dx*dy>score or (dx*dy==score and d<dist) then best,score,dist=a,dx*dy,d end
 end
 return best,score
end
local function choose(x,a)
 local l,r=x-a[1],a[3]-x-600
 if l>=span and l>=r then return "left" end
 if r>=span then return "right" end
 return "down"
end
local function offsets(dx,dy,side)
 local changed=dx~=base or dy~=rise
 if not changed and side==edge then return end
 base,rise,edge=dx,dy,side
 SKIN:Bang("!SetVariable","MainX",tostring(dx))
 SKIN:Bang("!SetVariable","MainY",tostring(dy))
 SKIN:Bang("!SetVariable","EditorX",side=="right" and "613" or "0")
 if changed then SKIN:Bang("!SetAnchor",tostring(dx),tostring(dy)) end
 SKIN:Bang("!UpdateMeter","*")
end
function Initialize()
 root=SKIN:ReplaceVariables("#@#")
 local function choice(name,fallback)
  local f=io.open(root..name,"r")
  if not f then return fallback end
  local v=f:read("*l")
  f:close()
  return v and v:match("^[AD][LR]$") and v or fallback
 end
 -- Keep the prompt independent of the readout and its companion cards.
 restore(choice("dose-layout.txt","AR"))
 local promptPref=choice("confirm-layout.txt","D"..opts.Dose.side)
 small=promptPref:sub(1,1)=="A"
 right=promptPref:sub(2,2)=="R"
 local saved=io.open(root.."editor-left.txt","r")
 if saved then legacy=tonumber(saved:read("*l"));saved:close();os.remove(root.."editor-left.txt") end
 cache={};graph={};stamp=0;last=0;pending=0;expanded=nil
 os.remove(root.."request")
 file("pulse","1")
end
local function canCancel()
 return state=="armed" or state=="zero" or state=="confirm" or state=="starting"
end
function Press(c)
 if c=="link" then
  if state=="dead" then SKIN:Bang("!Refresh");return end
  file("request",state=="off" and "on" or "off")
  return
 end
 if not live or state=="busy" then return end
 if c=="dose" then
  if editing then Edit("toggle");if state=="confirm" then return end end
  if mode~="C" then put("Status",var("resetfirst"));return end
  file("request",canCancel() and "X" or "D")
  return
 end
 if c=="C" and mode=="R" then put("Status",var("stopfirst"));return end
 if (c=="R" and mode=="R") or (c=="S" and mode~="R") then return end
 file("request",c)
end
local token,amount,measured,initial,confirmed
local origin,startValue,pressed
local function showValue()
 local offset=20-((amount+2)%5)*10
 if cache.offset~=offset then
  SKIN:Bang("!SetOption","Major","X",tostring(offset))
  SKIN:Bang("!UpdateMeter","Major")
  cache.offset=offset
 end
 local value=string.format("%.1f g",amount/10)
 local exact=measured and amount==initial
 put("DoseValue",value)
 put("MiniValue",value)
 put("DoseHint",exact and var("netdose") or "")
 local bean=var(measured and "beansOnly" or "usual")
 put("DoseBean",bean)
 put("MiniBean",bean)
end

function DragStart(i)
 if not token or state~="confirm" or small then return end
 pressed=nil
 origin=i
 startValue=amount
end
function DragTo(i)
 if not origin or not token or state~="confirm" or small then return end
 local n=math.min(2000,math.max(1,startValue+origin-i))
 if n~=amount then
  amount=n
  showValue()
  SKIN:Bang("!Redraw")
 end
end
function DragEnd(i)
 if i then DragTo(i) end
 origin=nil
end
function ArmAnswer(k)
 DragEnd()
 pressed=k
end
function ReleaseAnswer(k)
 if k==pressed then Answer(k) end
 pressed=nil
end
local function set(k,prop,value)
 SKIN:Bang("!SetOption",k,prop,tostring(value))
end
local function visible(group,on)
 SKIN:Bang(on and "!ShowMeterGroup" or "!HideMeterGroup",group)
 SKIN:Bang("!UpdateMeterGroup",group)
end
local selected,detail={},nil
function Paint(key)
 if not editing then return end
 set(key,"FontColor",selected[key] and "FFFFFFFF" or "FFFFFFAA")
 SKIN:Bang("!UpdateMeter",key)
 SKIN:Bang("!Redraw")
end
local function editor(y)
 if not editing then detail=nil end
 local h=50+40*#order+(detail and 78 or 0)
 local function at(k,dy) set(k,"Y",editing and y+dy or 0) end
 at("EditBack",0)
 set("EditBack","Shape","Rectangle 0,0,294,"..h.." | Fill Color 0,0,0,150 | StrokeWidth 0")
 at("EditTitle",22)
 at("EditDone",22)
 at("Dose",22)
 local row=62
 local hide={}
 for i,key in ipairs(order) do
  local o=opts[key]
  local on=o.show~="off"
  local more=detail==key
  at(key.."Check",row-8)
  for _,part in ipairs({"Box","Name","More"}) do
   local k=key..part
   at(k,row)
   selected[k]=(part=="More" and more) or (part~="More" and on)
   set(k,"SolidColor",part=="More" and more and "255,255,255,30" or "0,0,0,1")
   set(k,"FontColor",selected[k] and "FFFFFFFF" or "FFFFFFAA")
  end
  local box=key.."Check"
  set(box,"Shape","Rectangle 0,0,16,16,2 | StrokeWidth 1 | Stroke Color FFFFFF99 | Fill Color "..(on and "FFFFFFE5" or "00000000"))
  local pen=on and "202528FF" or "00000000"
  set(box,"Shape2","Line 3,8,7,12 | StrokeWidth 1.8 | Stroke Color "..pen)
  set(box,"Shape3","Line 6,12,13,4 | StrokeWidth 1.8 | Stroke Color "..pen)
  for _,code in ipairs({"L","R","W","pin","order"}) do
   local k=key..code
   if more then
    at(k,row+((code=="order" or code=="pin") and 75 or 38))
    if code=="order" then put(k,var(i==1 and "moveDown" or "moveUp")) end
    selected[k]=o.pos==code or (code=="pin" and (o.show=="pin" or o.pinned))
    set(k,"SolidColor",selected[k] and "255,255,255,42" or "255,255,255,10")
    set(k,"FontColor",selected[k] and "FFFFFFFF" or "FFFFFFAA")
   else
    set(k,"Y",0)
    table.insert(hide,k)
   end
  end
  row=row+40+(more and 78 or 0)
 end
 visible("Editor",editing)
 if editing and not live then SKIN:Bang("!HideMeter","Dose") end
 if editing then for _,k in ipairs(hide) do SKIN:Bang("!HideMeter",k) end end
end
-- A consecutive pair shares one row. A full-width card starts a row.
local function pack(items,y)
 local slots={}
 local i=1
 while i<=#items do
  local a,b=items[i],items[i+1]
  local wide=a.pos=="W"
  local pair=not wide and b and b.pos~="W"
  local height=pair and math.max(a.h,b.h) or a.h
  local x=a.pos=="R" and 306 or 0
  slots[a.key]={x=x,y=y,w=wide and 600 or 294,h=height}
  if pair then slots[b.key]={x=306-x,y=y,w=294,h=height} end
  y=y+height+13
  i=i+(pair and 2 or 1)
 end
 return slots,y
end
local shown={}
-- Read the compact numeric index only after the one-shot builder finishes.
local cups,ci,page,history={},1,1,false
local reviewRun,reviewPending,reviewMode,reviewActive,brewStart,reviewPaused
local function loadReviews()
 local f=io.open(root.."review.dat","r")
 if not f then return end
 local fresh={}
 local day,dayCount
 for line in f:lines() do
  local date,clock,tail=line:match("^(%d%d%d%d%-%d%d%-%d%d) (%d%d:%d%d:%d%d) (.*)$")
  if date then
   local v={}
   for word in tail:gmatch("%S+") do v[#v+1]=tonumber(word) end
   if #v>=124 and v[4]>=1 and #v==124+v[4]*10 then
    local c={date=date,time=clock,dose=v[1],kind=v[2],finish=v[3],rows={},flow={}}
    for i=1,v[4] do
     local r={}
     for j=1,10 do r[j]=v[4+(i-1)*10+j] end
     c.rows[i]=r
    end
    for i=#v-119,#v do c.flow[#c.flow+1]=v[i] end
    fresh[#fresh+1]=c
   end
  end
 end
 f:close()
 for i,c in ipairs(fresh) do
  if c.date~=day then day=c.date;dayCount={n=0,first=i} end
  dayCount.n=dayCount.n+1
  c.group=dayCount
 end
 cups=fresh;ci=1;page=1
end
local function refreshReviews()
 if opts.Review.show=="off" then return end
 if reviewRun then reviewPending=true;return end
 reviewRun=true
 SKIN:Bang("!CommandMeasure","ReviewBuilder","Run")
end
local function reviewHeight()
 local c=cups[ci]
 if not c then return 86 end
 return (#c.rows>4 and 137 or 106)+math.min(4,#c.rows)*28+(history and 218 or 0)
end
local function practice(c)
 local change,steady,noise,wait
 for i,r in ipairs(c.rows) do
  if r[10]>0 then noise=i
  else
   if not change or math.abs(r[8]-r[7])>math.abs(c.rows[change][8]-c.rows[change][7]) then change=i end
   if not steady or r[9]<c.rows[steady][9] then steady=i end
  end
  if i<#c.rows and (not wait or r[6]>c.rows[wait][6]) then wait=i end
 end
 local r=c.rows[change or 1]
 local a=change and string.format(var("rvChange"),change,r[7],r[8]) or var("rvBaseline")
 local b=steady and #c.rows>1 and string.format(var("rvSteady"),steady) or var("rvEven")
 local d=noise and string.format(var("rvNoise"),noise) or (wait and string.format(var("rvWait"),wait,c.rows[wait][6]) or var("rvBaseline"))
 return {a,b,d}
end
local function paintReview(slot,x,y,w)
 local c=cups[ci]
 local wide=w==600
 local function item(k,cx,cy,width,text,size)
  k="RV"..k
  if not slot or not cy then
   set(k,"Y",0);set(k,"X",0)
   SKIN:Bang("!HideMeter",k)
  else
   set(k,"X",x+math.floor(cx)); set(k,"Y",y+cy);set(k,"W",width)
   if size then set(k,"FontSize",size) end
   if text then put(k,text) end
   SKIN:Bang("!ShowMeter",k)
  end
  SKIN:Bang("!UpdateMeter",k)
 end
 local function num(v,n) return string.format(n==2 and "%.2f" or "%.1f",v) end
 visible("TileReview",slot~=nil)
 item("Title",wide and 61 or 48,22,94,nil,wide and 12 or 11)
 item("History",w-53,22,82,var(history and "rvClose" or "rvHistory"))
 item("Stamp",w/2,c and 22,wide and 280 or 108,c and (wide and c.date.."   "..c.time or c.date:sub(6).." "..c.time:sub(1,5)) or "",wide and 10 or 9)
 local summary=var(reviewRun and "rvBusy" or "rvBlank")
 local rows=c and #c.rows or 0
 if c then
  local total=c.rows[rows][4]
  summary=c.dose>0 and string.format(var("rvStats"),c.dose,total,total/c.dose) or string.format(var("rvWater"),total)
 end
 item("Summary",w/2,53,w-14,summary,wide and 12 or 10)
 local cols=wide and {31,116,220,320,427,547} or {19,78,0,0,163,253}
 local widths=wide and {48,90,96,90,110,90} or {32,74,0,0,94,76}
 for j=1,6 do
  local use=c and widths[j]>0
  item("H"..(j-1),cols[j],use and 83,widths[j],nil,wide and 10 or 9)
  for i=1,4 do
   local n=(page-1)*4+i
   local r=c and c.rows[n]
   local values=r and {string.format("%02d",n),num(r[3]),num(r[4]),num(r[2]-r[1]),num(r[5],2),num(r[6])}
   item("D"..(i-1)..(j-1),cols[j],use and r and 83+i*28,widths[j],r and values[j] or "",wide and 12 or 11)
  end
 end
 local bottom=83+math.min(4,rows)*28+31
 local pages=math.ceil(rows/4)
 local nav=pages>1 and bottom
 item("Prev",w-109,nav,29)
 item("Page",w-65,nav,55,page.."/"..pages)
 item("Next",w-21,nav,29)
 local detail=c and history
 local top=bottom+(pages>1 and 38 or 7)
 local dx=wide and 155 or 82
 local tx=wide and 441 or 226
 local a=wide and 110 or 62
 local b=wide and 110 or 48
 item("DayBack",dx-a,detail and top,27)
 item("Day",dx,detail and top,wide and 162 or 98,c and c.date)
 item("DayNext",dx+a,detail and top,27)
 item("CupBack",tx-b,detail and top,27)
 item("Cup",tx,detail and top,wide and 160 or 72,c and string.format(var("rvCup"),c.group.first+c.group.n-ci,c.group.n),wide and 11 or 9)
 item("CupNext",tx+b,detail and top,27)
 item("GraphTitle",w/2,detail and top+29,w-12,c and string.format(var("rvFlow"),math.floor(c.finish/60),math.floor(c.finish%60)))
 if detail and slot then
  local max=1
  for _,v in ipairs(c.flow) do max=math.max(max,v) end
  local path="0,48"
  for i,v in ipairs(c.flow) do path=path..string.format(" | LineTo %.2f,%.2f",i*(w-36)/120,48-v/max*46) end
  set("RVCurve","X",x+18);set("RVCurve","Y",y+top+48);set("RVCurve","Trace",path)
  SKIN:Bang("!ShowMeter","RVCurve")
 else
  set("RVCurve","X",0);set("RVCurve","Y",0);SKIN:Bang("!HideMeter","RVCurve")
 end
 SKIN:Bang("!UpdateMeter","RVCurve")
 local tips=detail and practice(c)
 for i=1,3 do item("Tip"..(i-1),w/2,detail and top+95+i*24,w-12,tips and tips[i],wide and 11 or 9) end
end

local function tile(key,slot)
 local name="Tile"..key
 shown[key]=slot~=nil
 local x,y,w,h=0,0,294,68
 if slot then x,y,w,h=base+slot.x,slot.y,slot.w,slot.h end
 set(name.."Back","X",x)
 set(name.."Back","Y",y)
 set(name.."Back","Shape","Rectangle 0,0,"..w..","..h.." | Fill Color 0,0,0,150 | StrokeWidth 0")
 if key=="Review" then paintReview(slot,x,y,w);return end
 if key=="Pour" then
  for i,suffix in ipairs({"Stage","Water","Wait"}) do
   local k=name..suffix
   local cx=x+w/2+(i-2)*(w==600 and 198 or 96)
   set(k.."Label","X",cx)
   set(k.."Label","Y",slot and y+h/2-15 or 0)
   set(k,"X",cx)
   set(k,"Y",slot and y+h/2+10 or 0)
   set(k,"W",w==600 and 185 or 106)
   set(k,"FontSize",w==600 and 18 or (i==2 and 13 or 15))
  end
  visible(name,slot~=nil)
  return
 end
 local center=x+w/2
 set(name.."Label","X",center-73)
 set(name.."Value","X",center+52)
 for _,suffix in ipairs({"Label","Value"}) do
  set(name..suffix,"Y",slot and y+h/2 or 0)
 end
 visible(name,slot~=nil)
end
-- Use the Windows Lua runtime clock (seconds) and the existing scale feed.
-- The segment number advances only after a sustained rise, never on a timeout.
local GAP=1.5
local function freshPour(t,w)
 return {n=0,grams=0,last=t,prev=w,plateau=w,mark=w,up=0,rest=true,stop=0}
end
local function feedPour(p,t,w)
 local dt=t-p.last
 local diff=w-p.prev
 p.last=t
 p.prev=w
 if dt>1 or dt<0 then
  -- A stalled UI cannot tell whether multiple pours passed. Do not invent a boundary.
  p.up=0
  if not p.rest and w>=p.mark-.3 then
   p.mark=w; p.rise=t; p.level=w; p.grams=math.max(0,w-p.base)
  end
  return
 end
 if math.abs(diff)>math.max(6,dt*35) or w<p.mark-1 then
  p.up=0
  p.bad=true
  return
 end
 if p.bad then
  if math.abs(w-p.mark)>.35 then return end
  p.bad=nil
 end
 if not p.rest then
  local quiet=t-p.rise
  if quiet>=1 and diff<.08 then p.stop=math.floor(quiet) end
  if quiet>=GAP and (diff<.08 or quiet-dt>=GAP-.001) then
   p.rest=true
   p.plateau=p.level
   p.up=0
  elseif w>p.mark+.24 then
   p.rise=t
   p.mark=w
  end
 end
 if p.rest then
  if p.n>0 then p.stop=math.floor(t-p.rise+.001) end
  if p.up>0 and (t-p.begin>1.4 or diff<-.25) then p.up=0 end
  if diff>.075 then
   if p.up==0 then p.begin=t; p.first=w-diff; p.big=0 end
   p.up=p.up+1
   p.big=math.max(p.big,diff)
  end
  if p.up<3 or w-p.first<.85 or w-p.plateau<.85 or p.big>.82*(w-p.first) then return end
  p.n=p.n+1
  p.base=p.plateau
  p.mark=w
  p.rise=t
  p.rest=false
  p.stop=0
 end
 if w>=p.mark-.24 then
  p.level=w
  p.grams=math.max(0,w-p.base)
 end
end
local pour,pausedAt,runVisible
local function updatePour(w)
 if opts.Pour.show=="off" or not live or not w or
    (mode~="R" and mode~="S" and state~="armed" and state~="starting" and not (state=="busy" and confirmed and pour)) then
  pour=nil;pausedAt=nil
 else
  local t=os.clock()
  if mode=="S" then
   pausedAt=pausedAt or t
  else
   if not pour and w>=-.3 and w<6 then
    pour=freshPour(t,0)
   end
   if pour then
    if pausedAt then
     local shift=t-pausedAt
     if pour.rise then pour.rise=pour.rise+shift end
     pour.up=0
     pour.last=t
    end
    feedPour(pour,t,w)
   end
   pausedAt=nil
  end
 end
 if shown.Pour then
  local p=pour and pour.n>0 and pour or nil
  local blank=var("emptyValue")
  put("TilePourStage",p and string.format("%02d",p.n) or blank)
  put("TilePourWater",p and string.format("%.1f g",p.grams) or blank)
  put("TilePourWait",p and string.format("%02d:%02d",math.floor(p.stop/60),p.stop%60) or blank)
 end
end
local function arrange()
 local items={}
 if token and not editing then
  items[1]={key="Prompt",pos=small and (right and "R" or "L") or "W",h=small and 144 or 172}
 end
 for _,key in ipairs(order) do
  local o=opts[key]
  if key=="Review" then
   local latest=cups[1]
   local ready=reviewPaused and live and mode=="S" and not reviewRun and latest and
       latest.date.." "..latest.time>=brewStart
   if o.show~="off" and (editing or (live and o.show=="pin") or ready) then
    table.insert(items,{key=key,pos=o.pos,h=reviewHeight()})
   end
  elseif o.show~="off" and (editing or o.show=="pin" or confirmed or (key=="Pour" and runVisible)) and
     not (key=="Dose" and token and not editing) then
   table.insert(items,{key=key,pos=o.pos,h=68})
  end
 end
 local x,y=originXY()
 local a=areaFor(x,y,monitors())
 local side=editing and choose(x,a) or "down"
 local mainH=live and 260 or 48
 local menuH=50+40*#order+(detail and 78 or 0)
 if editing and side=="down" then table.insert(items,1,{key="Editor",pos="W",h=menuH}) end
 local slots,depth=pack(items,0)
 local above,below=y-a[2],a[4]-y-mainH
 local up=depth>below and above>below
 local top=up and -depth or mainH+13
 local menuY=0
 if slots.Editor then menuY=top+slots.Editor.y
 elseif editing then menuY=math.min(0,math.max(-above,a[4]-y-menuH)) end
 local dy=math.max(0,-menuY,up and depth or 0)
 offsets(side=="left" and span or 0,dy,side)
 attached=editing or #items>0
 lastX,lastY,settled=x,y,true
 editor(menuY+dy)
 for _,s in pairs(slots) do s.y=s.y+dy+top end
 for _,key in ipairs(order) do tile(key,slots[key]) end
 return slots.Prompt and slots.Prompt.y or 0
end
local previousMode,held
local function readouts(w)
 if shown.Dose then
  put("TileDoseValue",confirmed and string.format("%.1f g",tonumber(confirmed)/10) or var("emptyValue"))
 end
 if shown.Ratio then
  local value=var("emptyValue")
  if confirmed and tonumber(confirmed)>0 then
   if mode=="S" and previousMode=="S" and held then
    value=held
   elseif (mode=="R" or mode=="S" or state=="armed" or state=="starting") and w and w>=0 then
    value=string.format("1 : %.1f",10*w/tonumber(confirmed))
   end
  end
  held=mode=="S" and value or nil
  put("TileRatioValue",value)
 else held=nil end
 previousMode=mode
end
-- Only one group is interactive. Park hidden meters at y=0 for DynamicWindowSize.
local function layout()
 local py=arrange()
 local asking=token and not editing
 DragEnd()
 pressed=nil
 local function place(group,prefix,visible,positions)
  if not visible then SKIN:Bang("!HideMeterGroup",group) end
  for name,y in pairs(positions) do
   SKIN:Bang("!SetOption",prefix..name,"Y",tostring(visible and 273+y or 0))
  end
  if visible then SKIN:Bang("!ShowMeterGroup",group) end
  SKIN:Bang("!UpdateMeterGroup",group)
 end
 SKIN:Bang("!SetVariable","RulerTop",asking and not small and tostring(py+74) or "0")
 for _,k in ipairs({"DoseBack","DoseScale","Major","IndexMark","DoseSizeIcon","MiniBack","MiniSideIcon","MiniSizeIcon"}) do set(k,"Y",py) end
 place("Prompt","Dose",asking and not small,{Title=22,Hint=22,Size=22,Minus=58,Value=58,Plus=58,Ignore=142,Bean=142,Accept=142})
 if (token or confirmed) and small then
  SKIN:Bang("!SetVariable","MiniX",right and "306" or "0")
  local dir=right and -1 or 1
  for i,v in ipairs({{8,-8,8,8},{-8,0,4,0},{-1,-5,4,0},{-1,5,4,0}}) do
   local shape=string.format("Line %d,%d,%d,%d | StrokeWidth 1.6 | Stroke Color FFFFFF99 | StrokeStartCap Round | StrokeEndCap Round",34+dir*v[1],293+v[2],34+dir*v[3],293+v[4])
   SKIN:Bang("!SetOption","MiniSideIcon",i==1 and "Shape" or "Shape"..i,shape)
  end
  SKIN:Bang("!SetOption","MiniSide","ToolTipText",var(right and "alignLeft" or "alignRight"))
 end
 place("Small","Mini",asking and small,{Side=20,Title=20,Size=20,Minus=62,Value=62,Plus=62,Ignore=114,Bean=114,Accept=114})
end
function Review(cmd)
 local c=cups[ci]
 if not c then refreshReviews();return end
 local g=c.group
 if cmd=="history" then history=not history;ci=1
 elseif cmd=="prev" or cmd=="next" then
  page=1+(page-1+(cmd=="prev" and -1 or 1))%math.ceil(#c.rows/4)
 elseif cmd=="dayback" and cups[g.first+g.n] then ci=g.first+g.n
 elseif cmd=="daynext" and g.first>1 then ci=cups[g.first-1].group.first
 elseif cmd=="cupback" and ci<g.first+g.n-1 then ci=ci+1
 elseif cmd=="cupnext" and ci>g.first then ci=ci-1
 else return end
 if cmd~="prev" and cmd~="next" then page=1 end
 layout();SKIN:Bang("!Redraw")
end
function ReviewReady()
 reviewRun=false;loadReviews();layout();SKIN:Bang("!Redraw")
 if reviewPending then reviewPending=nil;refreshReviews() end
end
function Edit(cmd)
 if cmd=="toggle" then
  editing=not editing
  if not editing then history=false;ci=1;page=1 end
 elseif editing then
  local key,action=cmd:match("^(%a+)%.(%a+)$")
  local o=opts[key]
  if not o then return end
  if action=="more" then
   if detail==key then detail=nil else detail=key end
   layout()
   SKIN:Bang("!Redraw")
   return
  elseif action=="pin" then
   o.pinned=not (o.show=="pin" or o.pinned)
   if o.show~="off" then o.show=o.pinned and "pin" or "auto" end
  elseif action=="order" then
   for i,name in ipairs(order) do
    if name==key then
     local j=i==1 and 2 or i-1
     if order[j] then order[i],order[j]=order[j],order[i] end
     break
    end
   end
  elseif action=="check" then
   local wasOff=o.show=="off"
   if not wasOff then o.pinned=o.show=="pin" end
   action=wasOff and (o.pinned and "pin" or "auto") or "off"
   o.show=action
   if wasOff and action~="off" and o.pos~="W" then
    for _,name in ipairs(order) do
     local other=opts[name]
     if name~=key and other.show~="off" and other.pos==o.pos then
      o.pos=o.pos=="L" and "R" or "L"
      o.side=o.pos
      break
     end
    end
   end
   position(key,o.pos)
  elseif action=="W" or action=="R" or action=="L" then
   position(key,action)
  else return end
  save()
 else return end
 layout()
 SKIN:Bang("!Redraw")
end
function Answer(k)
 DragEnd()
 if editing or not token or state~="confirm" then return end
 if k=="layout" or k=="side" then
  if k=="layout" then small=not small else right=not right end
  file("confirm-layout.txt",(small and "A" or "D")..(right and "R" or "L"))
  layout()
  SKIN:Bang("!Redraw")
  return
 end
 if k=="plus" then amount=math.min(2000,amount+1)
 elseif k=="minus" then amount=math.max(1,amount-1)
 elseif k=="bean" and not measured then amount=150
 else
  file("request",k..":"..token..":"..tostring(amount))
  return
 end
 showValue()
 SKIN:Bang("!Redraw")
end
local function prompt(line)
 local id,n,kind=line:match(" (%d+) (%d+) ([01])$")
 if state~="confirm" then id=nil end
 local dose=live and not id and line:match(" dose=(%d+)$") or nil
 local running=live and (mode=="R" or mode=="S")
 if id==token and dose==confirmed and expanded==live and runVisible==running then return end
 runVisible=running
 if id and id~=token then editing=false end
 confirmed=dose
 token=id
 if token then
  measured=kind=="1";amount=tonumber(n);initial=amount
  showValue()
 end
 layout()
end
-- Rebase only at startup or on a display topology change. Partial
-- visibility is intentional; never constrain an accessible header.
local function recover()
 local x,y=originXY()
 local a,overlap=areaFor(x,y,monitors())
 if overlap==0 then
  x=clamp(x,a[1],a[3]-600)
  y=clamp(y,a[2],a[4]-(live and 260 or 48))
  SKIN:Bang("!Move",tostring(x-base),tostring(y-rise))
 end
end
-- Reuse the existing heartbeat for display changes, including hot unplug.
local screens
local function geometry()
 local parts={}
 for i,a in ipairs(monitors()) do parts[i]=table.concat(a,",") end
 return table.concat(parts,";")
end
function Mount()
 screens=geometry()
 mounted=true
 if legacy then
  local x,y=originXY()
  if x==legacy then SKIN:Bang("!Move",tostring(x+span),tostring(y)) end
  legacy=nil
 end
 recover()
end
function Update()
 if not mounted then return 0 end
 if attached then
  local x,y=originXY()
  if x~=lastX or y~=lastY then
   lastX,lastY,settled=x,y,false
  elseif not settled then layout() end
 end
 local now=os.time()
 if now-stamp>=4 then
  file("pulse","1");stamp=now
  local current=geometry()
  if current~=screens then screens=current;recover();layout() end
 end
 local f=io.open(root.."status.dat","r")
 local line=""
 if f then line=f:read("*l") or "";f:close() end
 local ts,st,w,q,t,m,b=line:match("^(%d+) (%a+) (%S+) (%S+) (%d+) (%S+) (%S+)")
 if not ts or now-tonumber(ts)>14 then st="dead";w="-" end
 state=st;mode=m;live=w~="-"
 local current=live and mode or "-"
 if current~=reviewMode then
  reviewPaused=current=="S" and reviewMode=="R" and brewStart~=nil
  if current=="R" and not brewStart then
   brewStart=os.date("%Y-%m-%d %H:%M:%S",tonumber(ts)-tonumber(t)-2)
  elseif current~="S" and current~="R" then brewStart=nil end
  if not editing then history=false;ci=1;page=1 end
 end
 prompt(line)
 local active=opts.Review.show~="off"
 if active and not reviewActive then
  loadReviews();layout()
  if current~="R" then refreshReviews() end
 elseif active and current~=reviewMode then
  if current~="R" and (reviewMode=="R" or current=="S") then refreshReviews() end
  layout()
 end
 reviewMode=current;reviewActive=active
 readouts(tonumber(w))
 if opts.Pour.show~="off" or pour then updatePour(tonumber(w)) end
 if expanded~=live then
  SKIN:Bang("!SetVariable","BodyOn",live and "1" or "0")
  expanded=live;graph={};last=0
  SKIN:Bang(live and "!ShowMeterGroup" or "!HideMeterGroup","Details")
  SKIN:Bang("!SetOption","Dot","Shape","Ellipse 19,24,4 | Fill Color "..(live and "62D98BFF" or "FFFFFF77").." | StrokeWidth 0")
  SKIN:Bang("!UpdateMeter","Dot")
  SKIN:Bang("!UpdateMeterGroup","Details")
 end
 put("Link",var((st=="off" or st=="dead") and "connect" or "disconnect"))
 local label=st
 if st=="live" then label=({R="running",S="paused",C="live"})[m] or st end
 put("Status",var(label))
 put("Charge",live and b~="-" and ("~"..b.."%") or "")
 if live then
  put("Dose",var(state~="confirm" and canCancel() and "cancel" or "dose"))
  put("Weight",w)
  put("Flow",q)
  local n=tonumber(t)
  put("Time",string.format("%02d:%02d",math.floor(n/60),n%60))
  put("Start",var(m=="S" and "resume" or "start"))
  local v=tonumber(q) or 0
  if now~=last then
   last=now;table.insert(graph,v)
   if #graph>60 then table.remove(graph,1) end
  else graph[#graph]=math.max(graph[#graph] or 0,v) end
  local peak=0
  for i,a in ipairs(graph) do peak=math.max(peak,a) end
  local path="16,180"
  for i,a in ipairs(graph) do
   path=path..string.format(" | LineTo %.1f,%.1f",16+568*(60-#graph+i)/60,180-47*a/math.max(10,peak))
  end
  if path~=cache.path then
   cache.path=path
   SKIN:Bang("!SetOption","Graph","Curve",path)
   SKIN:Bang("!UpdateMeter","Graph")
   put("Peak",var("peak")..string.format(" %.1f g/s",peak))
  end
 end
 return live and 1 or 0
end
