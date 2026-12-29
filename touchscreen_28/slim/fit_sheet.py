"""A4, 1:1 portrait body, longitudinal profile and carrier overlay."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Rectangle
import numpy as np
import portrait as P

C=P.C
fig=plt.figure(figsize=(297/25.4,210/25.4))
ax=fig.add_axes([0,0,1,1],xlim=(0,297),ylim=(0,210),aspect="equal")
ax.axis("off")
ink="#253632"
def label(x,y,s,size=8,**kw):
    ax.text(x,y,s,fontsize=size,color=ink,**kw)
def rounded(x,y,w,h,r,**kw):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",lw=.7,**kw))
def rear(x,y):
    return np.array([y-P.Y0,P.X0+P.LENGTH-x])
def line(points,**kw):
    xx,yy=zip(*points);ax.plot(xx,yy,lw=.7,**kw)
label(12,192,"Portrait player / physical fit",20,weight="bold")
label(12,183,"Print on A4 landscape at 100%. Check the scale bar before comparing the sheet to the hardware.",9)
bottom=44
left=25.
rounded(left-12.5,bottom+12.5,82,92,4.5,ec="#a2a399",fc="none",ls="--")
body=P.portrait(P.body_blank(0,0,1)).faces("<Z").wires().val()
perimeter=np.array([v.toTuple()[:2] for v in body.positions(np.linspace(0,1,1100).tolist())])
front=perimeter.copy()
front[:,0]=P.WIDTH-front[:,0]
ax.add_patch(Polygon(front+[left,bottom],closed=True,fc="#e0e5df",ec=ink,lw=.7))
rounded(left+3.5+P.LCD_OVERLAP,bottom+P.X0+P.LENGTH-C.ROOT_X+P.LCD_OVERLAP,50-2*P.LCD_OVERLAP,69.2-2*P.LCD_OVERLAP,.6,fc="#4a5451",ec=ink)
rect=Rectangle((left+6.9,bottom+P.X0+P.LENGTH-P.GLASS_X-2.6-57.6),43.2,57.6,fc="#768986",ec="none")
ax.add_patch(rect)
label(left,bottom-7,"Front",11,weight="bold")
label(12,bottom-13,"Dashed outline shows the previous 82 × 92 mm case.",7)
# Evaluate the two CAD Bezier ramps in the same longitudinal datum.
profile=[(P.X0,P.DEPTH),(43.5,P.DEPTH)]
for pts in [[(43.5,12.9),(47.3,12.9),(49.4,11.3),(53.2,11.3)],
            [(67.5,11.3),(71.3,11.3),(73.4,12.9),(77.2,12.9)]]:
    points=np.array(pts)
    for t in np.linspace(0,1,25):
        profile.append(tuple(np.array([(1-t)**3,3*(1-t)**2*t,3*(1-t)*t*t,t**3])@points))
profile.extend([(P.X0+P.LENGTH,P.DEPTH),(P.X0+P.LENGTH,0),(P.X0,0)])
sx=104.
ax.add_patch(Polygon([(sx+z,bottom+P.X0+P.LENGTH-x) for x,z in profile],closed=True,ec=ink,fc="#bdc9c2",lw=.65))
for x,t in [(12,"12.9"),(60,"11.3")]:
    y=bottom+P.X0+P.LENGTH-x
    line([(sx+float(t),y),(sx+18,y)],color=ink);label(sx+19,y-1,t+" mm",7)
label(sx,bottom-7,"Side",11,weight="bold")
ox,oy=151.,bottom
ax.add_patch(Polygon(perimeter+[ox,oy],closed=True,fill=False,ec="#a2a399",lw=.7))
outline=[rear(*pt)+[ox,oy] for pt in C.OUTLINE]
ax.add_patch(Polygon(outline,closed=True,ec=ink,fc="#dbe8df",lw=.65))
for p in C.lands():
    x,y=rear(p.x,p.y)+[ox,oy]
    if p.shape=="circle":
        ax.add_patch(Circle((x,y),p.w/2,fc="#a57c43",ec="none"))
        if p.drill:ax.add_patch(Circle((x,y),p.drill/2,fc="white",ec="none"))
    else:ax.add_patch(Rectangle((x-p.h/2,y-p.w/2),p.h,p.w,fc="#a57c43",ec="none"))
for x,y in C.LOCATORS:
    ax.add_patch(Circle(rear(x,y)+[ox,oy],.9,fc="white",ec=ink,lw=.6))
for t in (C.LCD,C.TOUCH):
    x,y=rear(t.mouth,t.y)+[ox,oy]
    ax.add_patch(Rectangle((x-t.body_width/2,y),t.body_width,6.4,fc="none",ec=ink,lw=.7))
    ax.annotate("",(x,y-.3),(x,y-6),arrowprops=dict(arrowstyle="->",lw=.7,color=ink))
    label(x,y-8,t.ref,6,ha="center")
    ax.add_patch(Circle((x+(t.pins-1)*.25,y),.37,fc=ink,ec="none"))
x,y=rear(P.CELL_X+34,P.CELL_Y)+[ox,oy]
ax.add_patch(Rectangle((x,y),50,34,lw=.6,ec="#83958a",fc="none",ls=":"))
label(x+25,y+15,"Cell allowance",7,ha="center")
label(ox,bottom-7,"Carrier and rear datum",11,weight="bold")
label(216,149,"Dry fit",12,weight="bold")
for y,s in [(139,"Rear-load glass onto continuous rim."),(133,"Align the two locating holes."),(127,"Arrows mark flex insertion."),
           (117,"Dots mark flex pin 1."),(111,"LCD 1 meets J1 pad 18."),(105,"Touch 1 meets J2 pad 6."),
           (94,"Test real 0.30 mm flexes and latches."),(88,"Check both radii and seated reach."),(77,"Use a 50 × 34 × 10 mm cell dummy."),(71,"Fit the battery plug and three buttons."),(60,"Latch card, check closed wall,"),(54,"then check USB and headphones.")]:
    label(216,y,s,7.5)
line([(226,33),(276,33)],color=ink)
for x in (226,276):line([(x,31),(x,35)],color=ink)
label(251,25,"50 mm",8,ha="center")
fig.savefig(C.HERE/"fit_sheet.pdf")
