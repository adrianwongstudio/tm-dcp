"""Build docs/d/<district>/inyear.xlsx - the in-year workbook area directors
take into a
conversation with club officers.

One row per club: what the dashboard says today, what is still reachable, the
membership position, and the twelve underlying goal counts so an officer can
see exactly which number is short and by how much. Reads that district's
live.json, so run build_district.py for the district first.
"""
import os,sys,json,collections,datetime
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import common as C
import dcp
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter

_p = C.p

TARGETS = dcp.TARGETS
ROWLBL  = dcp.ROW_NAMES

HDRF=Font(bold=True,color="FFFFFF",size=10); HDRB=PatternFill("solid",fgColor="004165")
SUBB=PatternFill("solid",fgColor="2E5A94")
MET =PatternFill("solid",fgColor="D6EBDA"); SHORT=PatternFill("solid",fgColor="FBE0DD")
SHUT=PatternFill("solid",fgColor="E4E9ED")
BOLD=Font(bold=True); MUT=Font(color="6E828F",size=9)
THIN=Border(bottom=Side(style='thin',color="D7DEE4"))

def prior_year(district):
    """Last closed year's final score, for context in the conversation.

    Reads docs/d/<district>/data.json rather than data/rows.json: rows.json is a local
    build artefact and is gitignored, so on a fresh checkout - the monthly
    workflow, for instance - it is absent and these columns silently vanish
    from the workbook. data.json is committed, so every build agrees.
    """
    f=_p('docs','d',district,'data.json')
    if not os.path.exists(f): return {},''
    d=json.load(open(f,encoding='utf-8'))
    years=d.get('years') or []
    if not years: return {},''
    last=years[-1]
    out={}
    for c in d.get('clubs',[]):
        y=(c.get('y') or {}).get(last)
        if y and y.get('f') is not None:
            out[c['n']]=(y['f'], y.get('st') or '')
    return out,last

def coaches(district):
    """{club number: (names, begin dates)} from coaches.json, if there is one."""
    f=_p('docs','d',district,'coaches.json')
    if not os.path.exists(f): return {}
    with open(f,encoding='utf-8') as fh:
        return {n:tuple("; ".join(c[i] for c in v) for i in (0,1))
                for n,v in json.load(fh).items()}

def visit_cells(club):
    """November and May area director visits; blank where the export had no word."""
    vis=club.get('vis')
    return ["yes" if v else "no" for v in vis] if vis else ["",""]

def plan_cell(csp):
    """The export's Y/N Club Success Plan; blank where it was not published."""
    return {"Y":"submitted","N":"not yet"}.get(csp,"")

def build(district):
    L=json.load(open(_p('docs','d',district,'live.json'),encoding='utf-8'))
    prior,pyl=prior_year(district)
    coach=coaches(district)
    wb=Workbook(); ws=wb.active; ws.title="Club Health"

    head=["Division","Area","Club No","Club Name","Goals met","of 10","Ceiling",
          "Best still possible","Nov visit","May visit","Members","Base","Net growth","Membership rule met for",
          "Next deadline","What closes then","Club Success Plan"]
    head+= [f"{ROWLBL[i]} (need {TARGETS[i]})" for i in range(12)]
    head+= [f"{pyl} final",f"{pyl} status"] if pyl else []
    head+= ["Club coach","Coach began"]
    ws.append(head)
    for c in range(1,len(head)+1):
        cell=ws.cell(row=1,column=c); cell.font=HDRF
        cell.fill=HDRB if c<=17 else SUBB
        cell.alignment=Alignment(vertical='center',wrap_text=True,horizontal='center')
    ws.row_dimensions[1].height=46

    clubs=sorted(L['clubs'],key=lambda c:(c['d'] or 'zz',c['a'] or 'zz',c['m'].lower()))
    for c in clubs:
        pf,pst=prior.get(c['n'],(None,''))
        row=[c['d'],c['a'],int(c['n']),c['m'],c['met'],10,c['ceil'],c['best'] or "none",
             *visit_cells(c),c['md'],c['mb'],c['ng'],c['memlv'] or "none",
             (datetime.date.fromisoformat(c['nd']) if c['nd'] else None),c['ndl'] or "",
             plan_cell(c.get("csp"))]
        row+= [(c['v'][i] if c['v'][i] is not None else "") for i in range(12)]
        if pyl: row+=[pf,pst]
        row+=coach.get(c['n'],("",""))
        ws.append(row)
        r=ws.max_row
        # shade each goal cell by whether it is met, and grey out shut windows
        for i in range(12):
            cell=ws.cell(row=r,column=18+i)
            cell.alignment=Alignment(horizontal='center')
            v=c['v'][i]
            # rows 8+9 share goal 9, rows 10+11 share goal 10
            state=c['st'][i] if i<8 else (c['st'][8] if i in (8,9) else c['st'][9])
            if v is not None and v>=TARGETS[i]: cell.fill=MET
            elif state=='d': cell.fill=SHUT
            else: cell.fill=SHORT
        ws.cell(row=r,column=5).font=BOLD
        ws.cell(row=r,column=6).font=MUT
        if c['nd']: ws.cell(row=r,column=15).number_format='dd mmm yyyy'
        if c['ceil']<5: ws.cell(row=r,column=7).fill=SHORT
        if not c['memok']: ws.cell(row=r,column=14).fill=SHORT
        if plan_cell(c.get('csp'))=="not yet":
            ws.cell(row=r,column=17).fill=SHORT
        for cc in range(1,len(head)+1): ws.cell(row=r,column=cc).border=THIN

    widths=[9,7,10,38,10,7,9,18,10,10,10,8,11,12,14,26,17]+[13]*12+([13,20] if pyl else [])+[34,22]
    for i,w in enumerate(widths[:len(head)],1): ws.column_dimensions[get_column_letter(i)].width=w
    ws.freeze_panes="E2"; ws.auto_filter.ref=f"A1:{get_column_letter(len(head))}{ws.max_row}"

    # ---- area rollup ----
    a2=wb.create_sheet("By Area")
    a2.append(["Division","Area","Clubs","Avg goals met","5+ DCP points",
               "On the way to 5+ DCP","Cannot reach it","Short on next window","Meet membership rule"])
    for cc in range(1,10):
        cell=a2.cell(row=1,column=cc); cell.font=HDRF; cell.fill=HDRB
        cell.alignment=Alignment(vertical='center',wrap_text=True,horizontal='center')
    a2.row_dimensions[1].height=46
    nxt=(L['agg'].get('close') or [{}])[0]
    grp=collections.defaultdict(list)
    for c in clubs: grp[(c['d'],c['a'])].append(c)
    for (d,a),g in sorted(grp.items(),key=lambda k:(k[0][0] or 'zz',k[0][1] or 'zz')):
        soon=sum(1 for c in g if c['nd']==nxt.get('date'))
        a2.append([d,a,len(g),round(sum(c['met'] for c in g)/len(g),2),
                   sum(1 for c in g if c['met']>=5),
                   sum(1 for c in g if c['met']<5 and not c['out']),
                   sum(1 for c in g if c['out']),soon,
                   sum(1 for c in g if c['memok'])])
    for i,w in enumerate([9,7,8,14,17,18,16,20,20],1): a2.column_dimensions[get_column_letter(i)].width=w
    a2.freeze_panes="C2"; a2.auto_filter.ref=a2.dimensions

    # ---- read me ----
    rm=wb.create_sheet("Read me",0)
    lines=[(f"{C.district_name(district)} - Distinguished Club Program, year in progress",True),
      ("",False),
      (f"Program year {L['py']}. Dashboard snapshot {L['asof']}. Built {L['generated']}.",False),
      (f"{L['days']} days remain until 30 June {L['py'][-4:]}, when these scores become final.",False),
      ("",False),
      ("Goals met counts 10 goals, not 12 rows",True),
      ("The club report prints twelve rows, but the DCP awards ten goals: the two officer-training",False),
      ("rows together earn one goal, and so do the two administrative rows. Counting rows instead of",False),
      ("goals overstates almost every club. The figures here follow the dashboard's own count.",False),
      ("",False),
      ("Ceiling",True),
      ("Goals already met plus those whose window is still open. It can only fall. A club whose",False),
      ("ceiling is below five can no longer be Distinguished this year, however well it finishes.",False),
      ("A club without a Club Success Plan is also counted as unable to reach Distinguished.",False),
      ("",False),
      ("Which windows close, and when",True)]
    for c in (L['agg'].get('close') or []):
        tail=f"{c['clubs']} clubs short" if c.get('open',True) else f"window opens {c['opens']}"
        lines.append((f"   {c['lbl']} - closes {c['date']} ({c['days']} days) - {tail}",False))
    lines+=[("",False),("Membership rule",True),
      ("Each level also needs members: Distinguished 20, or a net growth of three over base; Select 20,",False),
      ("or a net growth of five; President's 20; Smedley 25.",False),
      ("",False),("Colour",True),
      ("Green means the goal is met, pink means short, grey means the window has closed.",False),
      ("",False),
      ("Source: dashboards.toastmasters.org, read for each club individually.",False)]
    for t,b in lines:
        rm.append([t])
        if b: rm.cell(row=rm.max_row,column=1).font=BOLD
    rm.column_dimensions['A'].width=104

    p=_p('docs','d',district,'inyear.xlsx'); wb.save(p)
    print(f"wrote {p}  {os.path.getsize(p)/1024:.0f} KB  clubs={len(clubs)} areas={len(grp)}")
    return p

if __name__=='__main__':
    if len(sys.argv)!=2: sys.exit("usage: uv run scripts/gen_inyear_xlsx.py <district id>")
    build(sys.argv[1])
