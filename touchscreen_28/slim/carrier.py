"""Portrait carrier in the panel datum. X points toward the grip, Y across the case."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parents[1]))
from touchscreen_28.carrier import Tail, placement_lands, DAC_PINS, ENGAGE

COPPER_LAYERS = ["F.Cu","In1.Cu","In2.Cu","B.Cu"]
X0,Y0,WIDTH,LENGTH = -3.2,35.5,57.,117.
THICKNESS, PCB_Z = .8, 5.58
TOP, ROOT_X = PCB_Z+THICKNESS, 73.15
MATE_Z = TOP+.9
LCD = Tail("J1",18,64,3.38,52.3,.8,ROOT_X,MATE_Z)
TOUCH = Tail("J2",6,81.75,.88,34.95,.6,ROOT_X,MATE_Z)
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

def case_xy(x,y):
    return round(y-Y0,4),round(X0+LENGTH-x,4)


def lands():
    sd_pads = [(SD[0]-2.54*i,SD[1]-2.54) for i in range(1,10)]
    return placement_lands(XIAO,sd_pads,(LCD,TOUCH),DAC_PADS,BATTERY_PADS,PASSIVES)
