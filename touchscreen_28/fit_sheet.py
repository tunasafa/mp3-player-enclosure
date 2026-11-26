"""Life-size rear-view overlay and carrier artwork for the unpowered hardware trial."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle, FancyBboxPatch
from matplotlib import rcParams
import carrier as C
from build import WIDTH,LENGTH,LCD_X,LCD_Y,LCD_LENGTH,LCD_WIDTH,PACK_X,PACK_Y,PACK,DAC_X,DAC_FAR_Y

rcParams["font.family"]="DejaVu Sans"
fig=plt.figure(figsize=(297/25.4,210/25.4))
ax=fig.add_axes([0,0,1,1],xlim=(0,297),ylim=(0,210),aspect="equal")
ax.axis("off")
ink="#243b35"
def text(x,y,s,size=8,color=ink,**kwargs):
    ax.text(x,y,s,fontsize=size,color=color,**kwargs)
def rect(x,y,w,h,fill,edge=ink,**kwargs):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=fill,edgecolor=edge,linewidth=.5,**kwargs))
def line(points,color=ink,lw=.7,**kwargs):
    xx,yy=zip(*points);ax.plot(xx,yy,color=color,linewidth=lw,**kwargs)
def arrow(a,b):
    ax.annotate("",xy=b,xytext=a,arrowprops=dict(arrowstyle="->",lw=.8,color=ink))
def add_outline(dx,dy):
    ax.add_patch(Polygon([(x+dx,y+dy) for x,y in C.OUTLINE],closed=True,color="#e2eee4",ec=ink,lw=.6))
    for x,y in C.LOCATORS:ax.add_patch(Circle((x+dx,y+dy),.9,color="white",ec=ink,lw=.5))

text(13,193,"2.8-inch player   /   carrier fit sheet",19,weight="bold")
text(13,183,"Rear view, lid removed. All geometry below is full size at 100% print scale. Positive X runs right, positive Y runs up.",9)
x,y=20,66
text(x,166,"Enclosure and returned flexes",11,weight="bold")
ax.add_patch(FancyBboxPatch((x,y),WIDTH,LENGTH,boxstyle="round,pad=0,rounding_size=4.5",fc="#f0f2ef",ec=ink,lw=.8))
rect(x+LCD_X,y+LCD_Y,LCD_LENGTH,LCD_WIDTH,"#d5dbe0")
rect(x+PACK_X,y+PACK_Y,*PACK[:2],"#d0ddc6")
rect(x+DAC_X,y+DAC_FAR_Y-33.54,25.4,33.54,"#d1d9c7")
text(x+48,y+19,"Single cell",8,ha="center")
text(x+15,y+21,"DAC",8,ha="center")
rect(x+32.5,y+39,16.5,7.5,"#eadbd7")
text(x+40.5,y+42.1,"Plug pair",5.5,ha="center")
for t in (C.LCD,C.TOUCH):
    w=(t.pins-1)*.5+1
    rect(x+t.mouth-6.4,y+t.y-t.body_width/2,6.4,t.body_width,"#908b86")
    rect(x+t.tip,y+t.y-w/2,C.ROOT_X-t.tip,w,"#e9bb70")
    line([(x+t.mouth,y+t.y-w/2-1),(x+t.mouth,y+t.y+w/2+1)],lw=.7)
    arrow((x+58,y+t.y),(x+50 if t is C.LCD else x+t.mouth+.4,y+t.y))
    text(x+65,y+t.y+1.4,str(t.pins)+"P",6,ha="center")
line([(x+C.ROOT_X,y+39),(x+C.ROOT_X,y+89)],lw=.5,ls="--")
for py,label in [(C.XIAO[1],"USB-C"),(C.SD[1]+13.85,"Card")]:
    arrow((x-6,y+py),(x+1,y+py));text(x-7,y+py-3.3,label,6,ha="center")
arrow((x+19.26,y-4),(x+19.26,y+1));text(x+22,y-4.4,"3.5 mm",6)
x,y=133,66
text(x,166,"Carrier, component side",11,weight="bold")
add_outline(x,y)
for p in C.lands():
    if p.shape=="circle":
        ax.add_patch(Circle((x+p.x,y+p.y),p.w/2,fc="#b4854a",ec="none"))
        if p.drill:ax.add_patch(Circle((x+p.x,y+p.y),p.drill/2,fc="white",ec="none"))
    else:rect(x+p.x-p.w/2,y+p.y-p.h/2,p.w,p.h,"#b4854a",edge="none")
for t in (C.LCD,C.TOUCH):
    rect(x+t.mouth-6.4,y+t.y-t.body_width/2,6.4,t.body_width,"none")
    flex1_y=y+t.y+(t.pins-1)*.25
    line([(x+t.mouth,flex1_y),(x+t.mouth+3,flex1_y)],lw=.55)
    text(x+t.mouth+3.6,flex1_y-.5,"F1",5)
    text(x+t.mouth+2,y+t.y-3,t.ref,6)
    arrow((x+t.mouth+9,y+t.y),(x+t.mouth+.4,y+t.y))
text(x+9,y+52,"U1",7);text(x+9,y+77,"U2",7)
text(x+12,y+37.3,"J3  DAC",6);text(x+52,y+47.8,"J4",6)
text(210,150,"J1   LCD",9,weight="bold");text(210,144,"Flex 1 meets socket pad 18 in this orientation.",7)
text(210,134,"J2   Touch",9,weight="bold");text(210,128,"Flex 1 meets socket pad 6 in this orientation.",7)
text(210,118,"U1   XIAO Plus",9,weight="bold");text(210,112,"USB-C mouth points to the left wall.",7)
text(210,102,"U2   Adafruit microSD",9,weight="bold");text(210,96,"Card enters from the left. Header stays inboard.",7)
text(210,86,"J3 / J4   Wired connections",9,weight="bold");text(210,80,"DAC leads approach from below.",7)
text(210,74,"Pack plug and mate lie in the board notch.",7)
text(13,49,"Physical check",10,weight="bold")
text(13,42,"Seat the panel and the 0.8 mm carrier blank in the tray. Align the printed carrier drawing to its two locating holes.",8)
text(13,36,"Lay both ribbons onto their marked mouths with their gold contacts facing the carrier. Check the seated tips, slack and both latch sweeps.",8)
text(13,30,"Keep the controller island and reinforced tips flat. Record any offset at the installed height before ordering the electrical board.",8)
line([(219,27),(269,27)],lw=1.1)
for v in [219,269]:line([(v,25),(v,29)],lw=1)
text(244,21,"50 mm print check",7,ha="center")
fig.savefig(C.HERE/"pcb/fit_sheet.pdf")
