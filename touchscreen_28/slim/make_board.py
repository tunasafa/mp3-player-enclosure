"""Build, route-import and finish the carrier with KiCad's own library. Run with KiCad's Python.

place  : write carrier.kicad_pcb and a .dsn for the autorouter
finish : read the routed .ses back, pour ground, stitch it, and save
"""
import json
import math
import sys
from pathlib import Path
import wx
import pcbnew
import carrier as C
import circuit as K

APP = wx.App(False)  # KiCad's Specctra export needs an application object.
PCB = C.HERE/"pcb/carrier.kicad_pcb"
MM = pcbnew.FromMM
LIBS = Path(sys.argv[2]) if len(sys.argv) > 2 else None
CLEAR, EDGE = .15, .25


def pt(x, y):
    return pcbnew.VECTOR2I(MM(round(x+70, 4)), MM(round(135-y, 4)))


def text(board, s, x, y, size=.9, angle=0, layer=pcbnew.F_SilkS, bold=False, just=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(pt(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size*(.2 if bold else .16)))
    t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    t.SetHorizJustify([pcbnew.GR_TEXT_H_ALIGN_CENTER, pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT][just])
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


def line(owner, a, b, width, layer):
    s = pcbnew.PCB_SHAPE(owner); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a)); s.SetEnd(pt(*b)); s.SetWidth(MM(width)); s.SetLayer(layer)
    owner.Add(s)


def rect(owner, x0, y0, x1, y1, width, layer):
    p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for a, b in zip(p, p[1:]+p[:1]):
        line(owner, a, b, width, layer)


def custom(board, part):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("carrier", part.ref)); fp.SetPosition(pt(part.x, part.y))
    # No paste: the module is soldered by hand after the factory has fitted the small parts.
    # Lands 24-31 face unused pads on its underside, so they stay covered and only reserve space.
    front, covered = pcbnew.LSET(), pcbnew.LSET()
    front.AddLayer(pcbnew.F_Cu); front.AddLayer(pcbnew.F_Mask); covered.AddLayer(pcbnew.F_Cu)
    for n, x, y, w, h, shape, drill in K.custom_pads(part.ref):
        p = pcbnew.PAD(fp); p.SetNumber(n); p.SetSize(pcbnew.VECTOR2I(MM(w), MM(h)))
        p.SetShape({"circle": pcbnew.PAD_SHAPE_CIRCLE, "roundrect": pcbnew.PAD_SHAPE_ROUNDRECT}[shape])
        if shape == "roundrect":
            p.SetRoundRectRadiusRatio(.15)
        if drill:
            p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetDrillSize(pcbnew.VECTOR2I(MM(drill), MM(drill)))
            p.SetLayerSet(pcbnew.PAD.PTHMask())
        else:
            p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetLayerSet(covered if 24 <= int(n) <= 31 else front)
        fp.Add(p); p.SetPosition(pt(x, y))
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE if part.ref != "U1" else pcbnew.FP_SMD)
    return fp


def place():
    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(MM(C.THICKNESS))
    ds.m_MinClearance = MM(CLEAR); ds.m_TrackMinWidth = MM(.15); ds.m_ViasMinSize = MM(.5)
    ds.m_ViasMinAnnularWidth = MM(.13); ds.m_MinThroughDrill = MM(.3); ds.m_CopperEdgeClearance = MM(EDGE)
    ds.m_HoleToHoleMin = MM(.25); ds.m_HoleClearance = MM(.2); ds.m_SolderMaskMinWidth = MM(0)
    ds.m_MinResolvedSpokes = 1  # The solid inner ground plane carries the current.
    settings = ds.m_NetSettings
    base = settings.GetDefaultNetclass()
    base.SetClearance(MM(CLEAR)); base.SetTrackWidth(MM(.18)); base.SetViaDiameter(MM(.6)); base.SetViaDrill(MM(.3))
    for width in sorted(set(K.POWER.values())):
        nc = pcbnew.NETCLASS(f"power_{width}"); nc.SetClearance(MM(CLEAR)); nc.SetTrackWidth(MM(width))
        nc.SetViaDiameter(MM(.6)); nc.SetViaDrill(MM(.3))
        settings.SetNetclass(nc.GetName(), nc)
        for net, w in K.POWER.items():
            if w == width:
                settings.SetNetclassPatternAssignment(net, nc.GetName())
    for name in K.NETS:
        board.Add(pcbnew.NETINFO_ITEM(board, name))
    nets = {n: board.FindNet(n) for n in K.NETS}
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
    for a, b in zip(C.OUTLINE, C.OUTLINE[1:]+C.OUTLINE[:1]):
        line(board, a, b, .05, pcbnew.Edge_Cuts)
    for part in K.PARTS:
        if part.footprint == "custom":
            fp = custom(board, part)
        else:
            lib, name = part.footprint.split(":")
            fp = pcbnew.FootprintLoad(str(LIBS/(lib+".pretty")), name)
            fp.SetFPID(pcbnew.LIB_ID(lib, name)); fp.SetPosition(pt(part.x, part.y))
            fp.SetOrientationDegrees(part.rot)
        fp.SetReference(part.ref); fp.SetValue(part.value)
        for field in (fp.Reference(), fp.Value()):
            field.SetLayer(pcbnew.F_Fab); field.SetTextSize(pcbnew.VECTOR2I(MM(.6), MM(.6))); field.SetTextThickness(MM(.1))
        for key, value in (("MPN", part.mpn), ("LCSC", part.lcsc), ("Description", part.note)):
            fp.SetField(key, value); fp.GetFieldByName(key).SetVisible(False)
        if part.group in ("module", "test"):
            fp.SetExcludedFromPosFiles(True)
        if part.group == "test":
            fp.SetExcludedFromBOM(True)
        for p in fp.Pads():
            pin, net = part.pins[p.GetNumber()]
            if not net:  # KiCad's own name for a pin that is deliberately left open.
                name = f"unconnected-({part.ref}-{pin.replace(' ', '_').replace('/', '{slash}')}-Pad{p.GetNumber()})"
                board.Add(pcbnew.NETINFO_ITEM(board, name))
                p.SetNet(board.FindNet(name))
            else:
                p.SetNet(nets[net])
        board.Add(fp)
        if part.footprint == "custom":
            lib = C.HERE/"pcb/carrier.pretty"; lib.mkdir(exist_ok=True)
            pcbnew.PCB_IO_KICAD_SEXPR().FootprintSave(str(lib), fp)
    for i, (x, y) in enumerate(C.LOCATORS):
        fp = pcbnew.FOOTPRINT(board); fp.SetReference(f"H{i+1}"); fp.SetValue("Locator"); fp.SetFPID(pcbnew.LIB_ID("carrier", "Locator")); fp.SetPosition(pt(x, y))
        p = pcbnew.PAD(fp); p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(MM(1.8), MM(1.8))); p.SetDrillSize(pcbnew.VECTOR2I(MM(1.8), MM(1.8)))
        p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask()); fp.Add(p); p.SetPosition(pt(x, y))
        fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
        fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
        board.Add(fp)
        if i == 0:
            pcbnew.PCB_IO_KICAD_SEXPR().FootprintSave(str(C.HERE/"pcb/carrier.pretty"), fp)
    for i, (x, y) in enumerate(K.FIDUCIALS):
        fp = pcbnew.FootprintLoad(str(LIBS/"Fiducial.pretty"), "Fiducial_1mm_Mask2mm")
        fp.SetFPID(pcbnew.LIB_ID("Fiducial", "Fiducial_1mm_Mask2mm")); fp.SetPosition(pt(x, y))
        fp.SetReference(f"FID{i+1}"); fp.Reference().SetLayer(pcbnew.F_Fab); fp.Value().SetLayer(pcbnew.F_Fab)
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY)
        board.Add(fp)
        for layer in (pcbnew.F_Cu,):  # Keep copper out of the camera's view.
            k = pcbnew.ZONE(board); k.SetIsRuleArea(True); k.SetLayer(layer)
            k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowCopperPour(True)
            k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
            o = k.Outline(); o.NewOutline()
            for j in range(16):
                q = pt(x+1.18*math.cos(j*math.pi/8), y+1.18*math.sin(j*math.pi/8)); o.Append(q.x, q.y)
            board.Add(k)
    zone(board, "GND", pcbnew.In1_Cu); zone(board, "3V3P", pcbnew.In2_Cu)
    ink(board)
    pcbnew.SaveBoard(str(PCB), board)
    dsn = Path(sys.argv[3])
    assert pcbnew.ExportSpecctraDSN(board, str(dsn))
    print("placed", len(K.PARTS), "parts")


def zone(board, net, layer, priority=0):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(board.FindNet(net))
    o = z.Outline(); o.NewOutline()
    for p in C.OUTLINE:
        q = pt(*p); o.Append(q.x, q.y)
    z.SetLocalClearance(MM(.2)); z.SetMinThickness(MM(.2)); z.SetAssignedPriority(priority)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(.25)); z.SetThermalReliefSpokeWidth(MM(.35))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
    return z


def ink(board):
    t = lambda *a, **k: text(board, *a, **k)
    F = pcbnew.F_SilkS
    rect(board, C.XIAO[0]-10.6, 74.4, C.XIAO[0]+10.3, 87.8, .12, F)
    t("USB", 2.2, 75.8, .9); t("XIAO S3 PLUS", 6.2, 85.9, .8)
    for i, (name, _) in enumerate(K.DAC_PINS):
        t("WS" if name == "WSEL" else name, C.DAC_PADS[i][0]-1.0, C.DAC_PADS[i][1], .8, 0, just=2)
    for i, (name, _) in enumerate(K.SD_PINS):
        t(name.split("/")[0], C.SD[0]-2.54*(i+1), C.SD[1]-1.0, .8)
    t("+", 25.0, 80.7, 1.3, bold=True); t("-", 25.0, 86.3, 1.3, bold=True)
    t("BATTERY", 30.6, 78.6, .8)
    t("DISPLAY", 33.4, 64, .8, 90); t("TOUCH", 50.0, 77.05, .8)
    t("VOL+", 38.0, 85.85, .8); t("VOL-", 44.9, 85.75, .8); t("PLAY", 57.3, 85.6, .8)
    for ref, net, x, y in K.TEST_PADS:
        t(net, x, y-1.6, .8)
    B = pcbnew.B_SilkS
    t("mytunas", 49, 66, 3.0, 0, B, True); t("Touchscreen 28 carrier  rev B", 49, 61.6, 1.1, 0, B)
    t("Solder BAT + and - here", 14.6, 84.4, .8, 0, B)
    t("+", 18.2, 80.1, 1.2, 0, B, True); t("-", 18.2, 82.1, 1.2, 0, B, True)


def stitch(board):
    """Ground vias on a grid wherever both outer pours and the plane are clear."""
    from shapely_free import clear_of
    added = 0
    gnd = board.FindNet("GND")
    items = [(t.GetNetname(), t) for t in board.GetTracks()]
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    x = 0
    while x < 68:
        y = 37.5
        while y < 91:
            if clear_of(C.OUTLINE, (x, y), .75):
                pos = pt(x, y)
                shape = pcbnew.SHAPE_CIRCLE(pos, MM(.3))
                ok = all(not p.GetEffectiveShape(pcbnew.F_Cu).Collide(shape, MM(.35)) and
                         not (p.IsOnLayer(pcbnew.B_Cu) and p.GetEffectiveShape(pcbnew.B_Cu).Collide(shape, MM(.35))) and
                         not (p.GetDrillSize().x and math.hypot(p.GetPosition().x-pos.x, p.GetPosition().y-pos.y) < p.GetDrillSize().x/2+MM(.8))
                         for p in pads)
                ok = ok and all(not t.GetEffectiveShape().Collide(shape, MM(.22 if n != "GND" else .1)) for n, t in items)
                if ok:
                    v = pcbnew.PCB_VIA(board); v.SetPosition(pos); v.SetWidth(MM(.6)); v.SetDrill(MM(.3)); v.SetNet(gnd)
                    board.Add(v); added += 1
            y += 3.4
        x += 3.4
    return added


def export(board):
    """Hand the finished copper to the enclosure, viewer and fit sheet."""
    def xy(p):
        return [round(p.x/1e6-70, 4), round(135-p.y/1e6, 4)]
    shapes = {pcbnew.PAD_SHAPE_CIRCLE: "circle", pcbnew.PAD_SHAPE_ROUNDRECT: "roundrect", pcbnew.PAD_SHAPE_RECT: "rect"}
    data = dict(pads=[], parts=[], tracks=[], vias=[])
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        if ref[0] in "HF":
            continue
        data["parts"].append([ref, fp.GetValue(), str(fp.GetFPID().GetLibItemName()), *xy(fp.GetPosition()), fp.GetOrientationDegrees()])
        for p in fp.Pads():
            w, h = p.GetSize().x/1e6, p.GetSize().y/1e6
            if round(p.GetOrientationDegrees()) % 180:
                w, h = h, w
            net = "" if p.GetNetname().startswith("unconnected-") else p.GetNetname()
            data["pads"].append([ref, p.GetNumber(), net, *xy(p.GetPosition()), w, h, shapes[p.GetShape()], p.GetDrillSize().x/1e6])
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            data["vias"].append([t.GetNetname(), *xy(t.GetPosition()), .6, t.GetDrill()/1e6])
        else:
            data["tracks"].append([t.GetNetname(), pcbnew.LayerName(t.GetLayer()), t.GetWidth()/1e6, *xy(t.GetStart()), *xy(t.GetEnd())])
    rows = ",\n".join(f'"{k}": [\n'+",\n".join(json.dumps(r) for r in v)+"]" for k, v in data.items())
    (C.HERE/"pcb/copper.json").write_text("{"+rows+"}\n")


def finish():
    board = pcbnew.LoadBoard(str(PCB))
    assert not list(board.GetTracks()), "start from a freshly placed board"
    assert pcbnew.ImportSpecctraSES(board, sys.argv[3])
    zone(board, "GND", pcbnew.F_Cu); zone(board, "GND", pcbnew.B_Cu)
    n = stitch(board)
    for z in board.Zones():
        z.UnFill()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(PCB), board)
    export(board)
    print("tracks", len(board.GetTracks()), "stitching vias", n)


if __name__ == "__main__":
    {"place": place, "finish": finish}[sys.argv[1]]()
