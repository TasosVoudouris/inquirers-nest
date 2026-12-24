import math, random
random.seed(7)
import pathlib; OUT=str(pathlib.Path(__file__).resolve().parent.parent/'assets'/'art')+'/'
import os; os.makedirs(OUT,exist_ok=True)
G='#a38750'; GR='#294438'; INK='#2f4a3d'
def f(x): return f'{x:.1f}'
def leaf(x,y,ang,L,W,stroke=GR,fill='none',sw=1.1,rib=True):
    tx,ty=x+L*math.cos(ang),y+L*math.sin(ang)
    mx,my=(x+tx)/2,(y+ty)/2; px,py=-math.sin(ang),math.cos(ang)
    c1=(mx+px*W,my+py*W); c2=(mx-px*W,my-py*W)
    d=f'M{f(x)} {f(y)}Q{f(c1[0])} {f(c1[1])} {f(tx)} {f(ty)}Q{f(c2[0])} {f(c2[1])} {f(x)} {f(y)}Z'
    s=f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>'
    if rib: s+=f'<path d="M{f(x)} {f(y)}L{f(x+(tx-x)*.8)} {f(y+(ty-y)*.8)}" stroke="{stroke}" stroke-width="{sw*.55}"/>'
    return s
def branch_arc(cx,cy,r,a0,a1,n,stroke=GR,L=17,W=5.5,olives=True):
    """olive branch along a circle arc from angle a0 to a1 (degrees, y down), tip at a1"""
    pts=[(cx+r*math.cos(math.radians(a0+(a1-a0)*t/60)),cy+r*math.sin(math.radians(a0+(a1-a0)*t/60))) for t in range(61)]
    d='M'+' L'.join(f'{f(x)} {f(y)}' for x,y in pts)
    s=f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="1.3" stroke-linecap="round"/>'
    sgn=1 if a1>a0 else -1
    for i in range(n):
        t=(i+.6)/(n+.2); a=math.radians(a0+(a1-a0)*t)
        x,y=cx+r*math.cos(a),cy+r*math.sin(a)
        tang=a+sgn*math.pi/2
        for side in (1,-1):
            ang=tang+side*0.62
            ll=L*(1-.35*t)
            s+=leaf(x,y,ang,ll,W*(1-.3*t),stroke=stroke)
        if olives and i%3==1:
            ox,oy=x+9*math.cos(a)*-1,y+9*math.sin(a)*-1
            s+=f'<ellipse cx="{f(ox)}" cy="{f(oy)}" rx="3.2" ry="4.4" transform="rotate({f(math.degrees(tang))} {f(ox)} {f(oy)})" fill="{stroke}" fill-opacity=".18" stroke="{stroke}" stroke-width=".9"/>'
    ta=math.radians(a1); x,y=cx+r*math.cos(ta),cy+r*math.sin(ta)
    s+=leaf(x,y,ta+sgn*math.pi/2,L*.7,W*.7,stroke=stroke)
    return s
def star(x,y,r,col=G,sw=1):
    return f'<path d="M{f(x)} {f(y-r)}Q{f(x)} {f(y)} {f(x+r)} {f(y)}Q{f(x)} {f(y)} {f(x)} {f(y+r)}Q{f(x)} {f(y)} {f(x-r)} {f(y)}Q{f(x)} {f(y)} {f(x)} {f(y-r)}Z" fill="{col}" fill-opacity=".85" stroke="none"/>'
def arc_text(cx,cy,r,text,idn,size=11,sp=4,col='#6c6656',top=False):
    if top: d=f'M{f(cx-r)} {f(cy)}A{r} {r} 0 0 1 {f(cx+r)} {f(cy)}'
    else: d=f'M{f(cx-r)} {f(cy)}A{r} {r} 0 0 0 {f(cx+r)} {f(cy)}'
    return (f'<defs><path id="{idn}" d="{d}"/></defs><text font-family="EB Garamond, Georgia, serif" font-size="{size}" letter-spacing="{sp}" fill="{col}">'
            f'<textPath href="#{idn}" startOffset="50%" text-anchor="middle">{text}</textPath></text>')
def medallion(cx=200,cy=200):
    return (f'<circle cx="{cx}" cy="{cy}" r="190" fill="#fbf7ee" fill-opacity=".55" stroke="{G}" stroke-width="1.4"/>'
            f'<circle cx="{cx}" cy="{cy}" r="184" fill="none" stroke="{G}" stroke-width=".7"/>'
            f'<circle cx="{cx}" cy="{cy}" r="178" fill="none" stroke="{G}" stroke-width="1" stroke-dasharray="1 4.5" stroke-linecap="round"/>')

# ---------------- nest (hero)
s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" role="img" aria-label="An engraved medallion: an olive sprout growing from a woven nest, within an olive wreath">']
s.append(medallion())
s.append(branch_arc(200,200,150,122,232,7))
s.append(branch_arc(200,200,150,58,-52,7))
s.append(arc_text(200,200,168,'SEMPER · INQUIRERE','arcN',12,5,'#6c6656'))
# stars / constellation
st=[(150,92),(176,70),(232,64),(262,96),(290,128),(118,130)]
s.append('<path d="M'+' L'.join(f'{x} {y}' for x,y in st[:5])+f'" fill="none" stroke="{G}" stroke-width=".6" stroke-dasharray="2 3" opacity=".7"/>')
for i,(x,y) in enumerate(st): s.append(star(x,y,4.5 if i%2==0 else 3))
# sprout
s.append(f'<path d="M199 246C196 205 198 168 208 128C212 112 214 104 214 92" fill="none" stroke="{GR}" stroke-width="2" stroke-linecap="round"/>')
for (x,y,a,L,W) in [(214,92,-80,20,6),(209,122,-25,30,9),(206,140,200,32,9),(201,172,-18,38,11),(199,196,195,40,11),(198,222,-12,30,9)]:
    s.append(leaf(x,y,math.radians(a),L,W,stroke=GR,fill='#294438',sw=1.3).replace('fill="#294438"','fill="#294438" fill-opacity=".08"'))
# nest bowl
bowl='M103 238Q106 300 200 306Q294 300 297 238Z'
s.append(f'<defs><clipPath id="bowl"><path d="{bowl}"/></clipPath></defs>')
tw=[]
for i in range(26):
    y0=238+random.uniform(-2,58); y1=238+random.uniform(-2,58); sag=random.uniform(6,26)
    x0=random.uniform(92,118); x1=random.uniform(282,308)
    tw.append(f'<path d="M{f(x0)} {f(y0)}Q200 {f(max(y0,y1)+sag)} {f(x1)} {f(y1)}" />')
s.append(f'<g clip-path="url(#bowl)" fill="none" stroke="{INK}" stroke-width="1.15" stroke-linecap="round">{"".join(tw)}</g>')
# engraved shading at the bottom of the bowl
hat=''.join(f'<path d="M{110+i*7} 300L{140+i*7} 250"/>' for i in range(0,26))
s.append(f'<g clip-path="url(#bowl)" fill="none" stroke="{INK}" stroke-width=".5" opacity=".35"><g transform="translate(0 0)">{hat}</g></g>')
s.append(f'<path d="{bowl}" fill="none" stroke="{INK}" stroke-width="1.6"/>')
s.append(f'<ellipse cx="200" cy="238" rx="97" ry="13" fill="#fbf7ee" stroke="{INK}" stroke-width="1.6"/>')
s.append(f'<ellipse cx="200" cy="239" rx="84" ry="8" fill="none" stroke="{INK}" stroke-width=".8" stroke-dasharray="6 3"/>')
# stray twigs
for (x0,y0,x1,y1) in [(96,236,80,226),(300,240,320,228),(112,262,92,270),(288,265,309,274),(150,300,138,312),(252,301,266,312)]:
    s.append(f'<path d="M{x0} {y0}Q{(x0+x1)/2} {min(y0,y1)-6} {x1} {y1}" fill="none" stroke="{INK}" stroke-width="1.1" stroke-linecap="round"/>')
s.append('</svg>')
open(OUT+'nest.svg','w').write(''.join(s))

# ---------------- owl on books with lamp (about/study)
def owl(ox=0,oy=0,sc=1,col=INK):
    g=f'<g transform="translate({ox} {oy}) scale({sc})" fill="none" stroke="{col}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'
    g+='<path d="M200 84C238 84 250 128 246 168C243 196 228 214 200 214C172 214 157 196 154 168C150 128 162 84 200 84Z" fill="#fbf7ee"/>'
    g+='<path d="M168 92L158 70L182 86M232 92L242 70L218 86"/>'
    g+='<path d="M200 102C186 94 166 98 162 116C160 132 176 142 192 136C197 133 200 128 200 122C200 128 203 133 208 136C224 142 240 132 238 116C234 98 214 94 200 102Z" stroke-width="1.1"/>'
    for cx in (181,219):
        g+=f'<circle cx="{cx}" cy="118" r="12"/><circle cx="{cx}" cy="118" r="7" stroke-width=".8"/><circle cx="{cx}" cy="118" r="4.2" fill="{col}"/><circle cx="{cx+1.6}" cy="116.4" r="1.2" fill="#fbf7ee" stroke="none"/>'
    g+=f'<path d="M200 126L194 136L200 146L206 136Z" fill="{G}" fill-opacity=".5"/>'
    g+='<path d="M160 140C150 168 158 196 178 210M240 140C250 168 242 196 222 210"/>'
    g+='<path d="M166 156Q172 176 186 190M234 156Q228 176 214 190" stroke-width=".9"/>'
    for r,row in enumerate(range(160,206,11)):
        for k in range(-2+(r%2),3,2) if r%2 else range(-2,3,2):
            x=200+k*9
            g+=f'<path d="M{x-4} {row}Q{x} {row+5} {x+4} {row}" stroke-width=".9"/>'
    g+='<path d="M186 212V222M182 212L178 222M190 212L194 222M214 212V222M210 212L206 222M218 212L222 222" stroke-width="1.3"/>'
    g+='</g>'; return g
s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" role="img" aria-label="An engraved medallion: the owl of Athena on a stack of books beside an oil lamp">', medallion()]
s.append(branch_arc(200,200,150,128,228,6))
s.append(branch_arc(200,200,150,52,-48,6))
s.append(arc_text(200,200,168,'ΓΝΩΘΙ · ΣΕΑΥΤΟΝ','arcS',12,6))
# books
bk=f'<g fill="#fbf7ee" stroke="{INK}" stroke-width="1.4" stroke-linejoin="round">'
bk+='<path d="M112 266H292V290H112Z"/><path d="M120 266V290M284 266V290" stroke-width=".8"/>'
bk+='<path d="M128 244H280V266H128Z"/><path d="M146 244V266M262 244V266" stroke-width=".8"/>'
bk+='<path d="M120 222H272V244H120Z"/><path d="M134 222V244M258 222V244" stroke-width=".8"/>'
bk+='</g>'
bk+=f'<g stroke="{G}" stroke-width=".9"><path d="M160 278H244M170 255H238M150 233H230"/></g>'
bk+=f'<path d="M100 290H304" stroke="{INK}" stroke-width="1.4"/><path d="M118 297H286" stroke="{INK}" stroke-width=".7"/>'
s.append(bk)
s.append(owl(0,8,1))
# lamp
lp=f'<g fill="none" stroke="{INK}" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round">'
lp+='<path d="M274 222C276 206 300 202 316 206C330 210 334 216 332 222Z" fill="#fbf7ee"/>'
lp+='<path d="M316 206L338 200Q344 200 340 206L332 214"/><path d="M274 214Q262 210 264 200Q266 194 272 198"/>'
lp+='<ellipse cx="300" cy="206" rx="7" ry="2.2"/><path d="M288 222V226H310V222"/></g>'
lp+=f'<path d="M340 196C334 186 338 176 344 168C346 178 352 184 348 194C346 198 342 199 340 196Z" fill="{G}" fill-opacity=".55" stroke="{G}" stroke-width="1"/>'
for a in range(-70,80,28):
    r=math.radians(a-90); s1=(344+16*math.cos(r),184+16*math.sin(r)); s2=(344+24*math.cos(r),184+24*math.sin(r))
    lp+=f'<path d="M{f(s1[0])} {f(s1[1])}L{f(s2[0])} {f(s2[1])}" stroke="{G}" stroke-width=".8"/>'
s.append(lp)
for (x,y,r) in [(120,110,4),(140,84,3),(276,90,3.5),(300,122,2.6)]: s.append(star(x,y,r))
s.append('</svg>')
open(OUT+'study.svg','w').write(''.join(s))

# ---------------- watermarks (single colour, used very faint)
W='#294438'
def svgw(body,vb='0 0 400 400'): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" fill="none" stroke="{W}" stroke-width="1.2" stroke-linecap="round">{body}</svg>'
# Euclid I.1
b='<circle cx="150" cy="220" r="100"/><circle cx="250" cy="220" r="100"/><path d="M150 220H250L200 133.4Z" stroke-width="1.8"/><path d="M200 133.4L200 306.6" stroke-dasharray="3 5"/>'
b+='<g fill="#294438" stroke="none"><circle cx="150" cy="220" r="3"/><circle cx="250" cy="220" r="3"/><circle cx="200" cy="133.4" r="3"/></g>'
b+='<g fill="#294438" stroke="none" font-family="Georgia,serif" font-size="18" font-style="italic"><text x="132" y="240">Α</text><text x="256" y="240">Β</text><text x="194" y="122">Γ</text></g>'
b+='<text x="200" y="372" text-anchor="middle" fill="#294438" stroke="none" font-family="Georgia,serif" font-size="13" letter-spacing="3">ΣΤΟΙΧΕΙΑ · Α΄ · α΄</text>'
open(OUT+'euclid.svg','w').write(svgw(b))
# Armillary sphere
b='<circle cx="200" cy="180" r="120" stroke-width="2"/><circle cx="200" cy="180" r="112"/>'
b+='<ellipse cx="200" cy="180" rx="120" ry="34"/><ellipse cx="200" cy="180" rx="120" ry="34" transform="rotate(-23.5 200 180)" stroke-width="5" stroke-opacity=".5"/>'
b+='<ellipse cx="200" cy="180" rx="34" ry="120"/><ellipse cx="200" cy="180" rx="120" ry="70" transform="rotate(60 200 180)"/>'
b+='<path d="M200 40V320" transform="rotate(-23.5 200 180)" stroke-width="1.6"/><circle cx="200" cy="180" r="10" fill="#294438" fill-opacity=".3"/>'
b+='<path d="M200 300V350M160 370Q200 340 240 370M150 370H250"/>'
open(OUT+'armillary.svg','w').write(svgw(b))
# Ionic column
def vol(cx,cy,sgn):
    pts=[];a=0
    for i in range(160):
        a=i*0.12; r=18*math.exp(-0.085*a)
        pts.append((cx+sgn*r*math.cos(a),cy+r*math.sin(a)))
    return '<path d="M'+' L'.join(f'{f(x)} {f(y)}' for x,y in pts)+'"/>'
b='<path d="M110 60H290M118 70H282" stroke-width="1.6"/>'
b+='<path d="M120 80Q200 96 280 80" stroke-width="1.4"/>'+vol(128,98,-1)+vol(272,98,1)
b+='<path d="M140 116Q200 128 260 116M152 128H248"/>'
for x in range(156,250,12): b+=f'<path d="M{x} 132V330"/>'
b+='<path d="M150 132V330M250 132V330" stroke-width="1.6"/><path d="M140 330H260M132 342H268M124 354H276" stroke-width="1.5"/><path d="M118 366H282" stroke-width="2"/>'
open(OUT+'column.svg','w').write(svgw(b))
# Quill and inkpot
b='<path d="M110 340C150 250 230 140 330 60C300 140 240 230 150 300Z" stroke-width="1.4"/><path d="M120 330C180 240 250 150 330 60"/>'
for i in range(14):
    t=i/14; x=130+t*180; y=315-t*230
    b+=f'<path d="M{f(x)} {f(y)}l{f(14-8*t)} {f(-4-6*t)}"/><path d="M{f(x)} {f(y)}l{f(-4)} {f(-16+6*t)}" stroke-opacity=".6"/>'
b+='<path d="M102 350L96 366"/><path d="M60 380V350Q60 336 86 336H118Q140 336 140 350V380Z" stroke-width="1.5"/><path d="M50 380H150"/><path d="M80 336V326H120V336"/>'
open(OUT+'quill.svg','w').write(svgw(b))
# Owl watermark (study / about)
open(OUT+'owl.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="140 60 120 170">{owl(0,0,1,"#294438")}</svg>'.replace('fill="#fbf7ee"','fill="none"'))
# Olive branch (home)
b=branch_arc(200,620,520,250,296,11,stroke=W,L=26,W=8)
open(OUT+'olive-branch.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 60 400 200">{b}</svg>')

# ---------------- ornaments
# olive rule: two small branches meeting at a central rosette
b=''
for sgn in (1,-1):
    pts=[]; 
    for i in range(30):
        x=200+sgn*(14+i*3.4); y=20+math.sin(i/30*math.pi)*-3
        pts.append((x,y))
    b+='<path d="M'+' L'.join(f'{f(x)} {f(y)}' for x,y in pts)+f'" stroke="{G}" stroke-width="1"/>'
    for k in range(6):
        x=200+sgn*(24+k*15); y=20-math.sin((k*15/3.4)/30*math.pi)*3
        L=14-k*1.3
        for side in (1,-1):
            a=math.radians(0 if sgn>0 else 180)+side*0.65
            b+=leaf(x,y,a,L,4.2,stroke=G,sw=.9,rib=False,fill='#a38750').replace('fill="#a38750"','fill="#a38750" fill-opacity=".25"')
b+=f'<circle cx="200" cy="20" r="4" fill="none" stroke="{G}"/><circle cx="200" cy="20" r="1.6" fill="{G}"/>'
for x in (189,211): b+=f'<circle cx="{x}" cy="20" r="1.1" fill="{G}"/>'
open(OUT+'olive-rule.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="80 6 240 28" fill="none">{b}</svg>')
# Greek meander tile
open(OUT+'meander.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="16" viewBox="0 0 24 16"><path d="M0 .8H24M0 15.2H24M3 15.2V4H19V12.4H9V7.6H14" fill="none" stroke="{G}" stroke-width="1.1" stroke-linecap="square"/></svg>')
print('ok')

# ---- scroll: the Lexicon (an open roll with Alpha and Omega)
import random as _r
_r.seed(4)
b = '<path d="M92 120H308M92 290H308" stroke-width="1.4"/>'
for x in (92, 308):
    b += f'<ellipse cx="{x}" cy="205" rx="18" ry="92" stroke-width="1.4"/><ellipse cx="{x}" cy="205" rx="7" ry="80" stroke-opacity=".5"/><path d="M{x} 113V97M{x} 313V297" stroke-width="2"/>'
for i, y in enumerate(range(182, 272, 14)):
    x = 128; d = f'M{x} {y}'; end = 272 - (40 if i == 5 else 0)
    while x < end:
        x2 = min(end, x + _r.randint(14, 30)); d += f'Q{(x + x2) / 2:.1f} {y - 2.5:.1f} {x2:.1f} {y:.1f}'; x = x2 + _r.randint(4, 9)
        if x < end: d += f'M{x} {y}'
    b += f'<path d="{d}" stroke-opacity=".55"/>'
b += '<path d="M140 166L158 130L176 166M146 154H170" stroke="#a38750" stroke-width="2.2" stroke-linejoin="round"/>'
b += '<path d="M224 166H238Q226 158 226 146A16 16 0 1 1 254 146Q254 158 242 166H256" stroke="#a38750" stroke-width="2.2" stroke-linejoin="round"/>'
b += '<path d="M188 148H212" stroke="#a38750" stroke-dasharray="2 4"/>'
open(OUT + 'scroll.svg', 'w').write(svgw(b))
