"""Portrait carrier in the panel datum. X points toward the grip, Y across the case."""
from dataclasses import dataclass
from functools import lru_cache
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
BATTERY_JACK = (29.6,83.5)
OUTLINE = [(-1.0,71.35),(24.45,71.35),(24.45,36.95),(30.2,36.95),
           (30.2,39.6),(34,39.6),(34,36.7),(65,36.7),(65,76.5),
           (68,76.5),(68,88.7),(65.7,91.15),(34,91.15),(34,88.75),
           (30.2,88.75),(30.2,91.15),(.9,91.15),(-1.0,89.25)]
LOCATORS = [(63.1,37.85),(60,90.15)]
SEATS = LOCATORS + [(22.7,90.1),(26.5,37.65)]
BUTTON_X = {"SW1":38.0,"SW2":46.5,"SW3":55.0}  # Volume up, volume down, play / power.
BUTTON_Y = 88.1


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


def case_xy(x,y):
    return round(y-Y0,4),round(X0+LENGTH-x,4)


@lru_cache(maxsize=1)
def copper():
    """Pads, tracks, vias and placements read back from the finished KiCad board."""
    return json.loads((HERE/"pcb/copper.json").read_text())


def lands():
    return [Pad(*row) for row in copper()["pads"]]
