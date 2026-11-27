"""Portrait carrier in the panel datum. X points toward the grip, Y across the case."""
from dataclasses import dataclass
from math import pi
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ENGAGE = 2.90  # Trial depth, 0.10 mm before the back wall in the closed FH12 CAD.

@dataclass(frozen=True)
class Tail:
    ref: str
    pins: int
    y: float
    root_z: float
    length: float
    mouth: float
    root_x: float
    mate_z: float

    @property
    def radius(self):
        return (self.mate_z-self.root_z)/2

    @property
    def tip(self):
        return self.mouth - ENGAGE

    @property
    def lead(self):
        return (self.tip - self.root_x + self.length - pi*self.radius)/2

    @property
    def body_width(self):
        return (self.pins-1)*0.5 + 4.6

    def flex_pin(self, socket_land):
        # Both flexes have pin 1 at high case Y. Both FH12s have land 1 at low Y.
        return self.pins + 1 - socket_land


COPPER_LAYERS = ["F.Cu","In1.Cu","In2.Cu","B.Cu"]
X0,Y0,WIDTH,LENGTH = -3.2,35.5,57.,117.
THICKNESS, PCB_Z = .8, 5.58
TOP, ROOT_X = PCB_Z+THICKNESS, 73.15
MATE_Z = TOP+.675  # Mid-plane between the closed CAD lower jaw (0.60) and latch (0.75).
PANEL_FACE = .55  # 0.40 mm continuous bezel + 0.15 mm tape trial
LCD = Tail("J1",18,64,PANEL_FACE+3.10,52.3,31.8761056745,ROOT_X,MATE_Z)
TOUCH = Tail("J2",6,81.75,PANEL_FACE+.60,34.95,52.7530964915,ROOT_X,MATE_Z)
XIAO = (10.3,81.1)
SD = (61.3,59.05)
DAC_PADS = [(28.5,52.6-2*i) for i in range(8)]
BATTERY_PADS = [(23,76.2),(23,79)]
OUTLINE = [(-1.0,71.35),(24.45,71.35),(24.45,36.95),(30.2,36.95),
           (30.2,39.6),(34,39.6),(34,36.7),(65,36.7),(65,76.5),
           (68,76.5),(68,88.7),(66,91.3),(44.1,91.3),(44.1,80.9),
           (24.8,80.9),(24.8,91.15),(.9,91.15),(-1.0,89.25)]
LOCATORS = [(63.1,37.85),(60,90.15)]
SEATS = LOCATORS + [(22.7,90.1),(26.5,37.65)]
PASSIVES = [
    *[(f"R{i}","47R",46,61+2*i,f"LED_K{i}","GND") for i in range(1,5)],
    ("R5","10k",31,76.4,"LCD_CS","3V3"),("R6","10k",31.8,54.8,"DAC_RST","GND"),
    ("C1","100nF",34,58,"3V3","GND"),("C2","4.7uF",37,72.7,"3V3","GND"),
    ("C3","100nF",48,76,"3V3","GND")]
LEGENDS = [(28.6,54.3,"DAC 1"),(24.9,76.2,"+"),(24.9,79,"-"),(35.5,71,"LCD"),
           (54,87,"TOUCH"),(LCD.mouth+2.1,68.25,"F1"),(TOUCH.mouth+2.1,83,"F1"),
           (54,61,"PORTRAIT"),(64,48,"SD"),(20,72.75,"U1")]

LCD_NETS = ["GND","LCD_RST","SPI_CLK","LCD_DC","LCD_CS","SPI_MOSI","","GND","3V3","3V3",
            "LED_K1","LED_K2","LED_K3","LED_K4","","","",""]
TOUCH_NETS = ["GND","TOUCH_RST","TOUCH_INT","I2C_SDA","I2C_SCL","3V3"]
DAC_NETS = ["3V3","GND","I2C_SCL","I2C_SDA","I2S_DATA","I2S_WS","I2S_BCLK","DAC_RST"]
DAC_PINS = ["JP3.1 VIN","JP3.2 GND","JP3.3 SCL","JP3.4 SDA","JP3.5 DIN",
            "JP3.6 WSEL","JP3.7 BCK","JP1.5 RST"]
SD_NETS = ["3V3","GND","SPI_CLK","SPI_MISO","SPI_MOSI","SD_CS","","",""]
# Positions correspond to the Plus library's physical pad numbers. 14 is VBUS.
XIAO_NETS = {1:"LCD_DC",2:"LCD_CS",4:"LCD_RST",5:"I2C_SDA",6:"I2C_SCL",8:"TOUCH_RST",
             9:"SPI_CLK",10:"SPI_MISO",11:"SPI_MOSI",12:"3V3",13:"GND",15:"I2S_DATA",
             16:"I2S_BCLK",17:"I2S_WS",18:"DAC_RST",22:"SD_CS",23:"TOUCH_INT",
             27:"GND",32:"BAT_PLUS",33:"GND"}


@dataclass(frozen=True)
class Pad:
    ref: str
    number: str
    net: str
    x: float
    y: float
    w: float
    h: float
    shape: str = "rect"
    drill: float = 0


def placement_lands(xiao, sd_pads, tails, dac_pads, battery_pads, passives):
    pads = []
    def add(ref,n,net,x,y,w,h,shape="rect",drill=0):
        pads.append(Pad(ref,str(n),net,round(x,4),round(y,4),w,h,shape,drill))

    # USB end of vendor footprint (+local X) faces case -X.
    for n,x,y,w,h,shape in json.loads((HERE/"pcb/xiao_lands.json").read_text()):
        add("U1",n,XIAO_NETS.get(n,""),xiao[0]-x,xiao[1]+y,w,h,shape)
    for t,nets in zip(tails,(LCD_NETS,TOUCH_NETS)):
        # KiCad FH12 local +Y (entry) = case +X. Contact 1 is at the low-Y end.
        origin = t.mouth - 4.4
        for i in range(t.pins):
            add(t.ref,i+1,nets[t.flex_pin(i+1)-1],origin-1.85,t.y + (i-(t.pins-1)/2)*0.5,1.3,0.3)
        for side in (-1,1):
            add(t.ref,"MP"+str((side+3)//2),"",origin+1.4,t.y+side*((t.pins-1)*0.25+1.9),2.2,1.8)
    for i,((x,y),net) in enumerate(zip(sd_pads,SD_NETS)):
        add("U2",i+1,net,x,y,1.6,1.6,"circle",0.9)
    for i,(p,net) in enumerate(zip(dac_pads,DAC_NETS)):
        add("J3",i+1,net,*p,1.5,1.5,"circle",0.8)
    for i,(p,net) in enumerate(zip(battery_pads,["BAT_PLUS","GND"])):
        add("J4",i+1,net,*p,2.0,2.0,"circle",1.0)
    for ref,_,x,y,net1,net2 in passives:
        for i,net in enumerate([net1,net2]):
            add(ref,i+1,net,x+(-0.95 if i==0 else 0.95),y,1.05,1.45)
    return pads


def case_xy(x,y):
    return round(y-Y0,4),round(X0+LENGTH-x,4)


def lands():
    sd_pads = [(SD[0]-2.54*i,SD[1]-2.54) for i in range(1,10)]
    return placement_lands(XIAO,sd_pads,(LCD,TOUCH),DAC_PADS,BATTERY_PADS,PASSIVES)
