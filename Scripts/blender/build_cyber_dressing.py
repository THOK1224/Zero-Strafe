"""城寨配套道具，米制底面原点。停机坪标线只作表面装饰。"""
import sys
from math import cos, sin, tau
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_cyber_kit_b import export_set, OUTPUT, SIDES, STEEL, CONCRETE, TRIM, CYAN, AMBER


def _lamp(m):
    m.box((0,0,.2),(3,.8,.4),None)
    m.box((0,0,.25),(3,.8,.3),STEEL,.025,.12,2)
    m.box((0,0,.05),(2.64,.56,.10),CYAN,.018,.09,2)
    for s in SIDES:
        m.box((0,s*.37,.05),(2.8,.06,.10),TRIM,.009)
        for i in range(-4,5):
            m.box((i*.3,s*.405,.25),(.14,.01,.1),AMBER)


def _mast(m):
    m.box((0,0,2.65),(.8,.8,5.3),None)
    m.box((0,0,5.55),(3,.8,.5),None)
    m.box((0,0,.43),(.8,.8,.86),CONCRETE,.04,.15,2)
    m.pipe((0,0,3.18),.24,4.64,2,STEEL)
    m.box((0,0,5.65),(3,.8,.30),STEEL,.03,.2,2)
    for z in (1,4.98):
        m.pipe((0,0,z),.30,.18,2,TRIM)
    for s in SIDES:
        m.box((0,s*.24,3.1),(.1,.03,3.5),CYAN)
        m.box((s*.91,0,5.4),(1.06,.64,.2),AMBER,.025)
        m.prism((0,0,0),[(s*x,z) for x,z in ((.22,4.55),(.22,4.9),(.91,5.3),(.57,5.3))],.2,TRIM)


def _beam(m):
    m.box((0,0,.32),(8,.5,.64),None)
    m.box((0,0,.32),(8,.22,.44),STEEL)
    for z in (.05,.59):
        m.box((0,0,z),(8,.5,.1),TRIM,.012)
    for x in range(-3,4):
        m.box((x,0,.32),(.1,.46,.44),STEEL,.01)
        for s in SIDES:
            m.box((x,s*.235,.32),(.06,.01,.3),AMBER)


def _duct(m):
    m.box((0,0,.4),(8,1.4,.8),None)
    m.box((0,0,.4),(8,1.28,.68),TRIM,.018,.12,0)
    for x in (-3.92,-2,0,2,3.92):
        m.box((x,0,.4),(.16,1.4,.8),STEEL,.012,.14,0)
    for s in SIDES:
        m.pipe((0,s*.37,.067),.054,8,0,STEEL)
        for i in range(-7,8):
            m.box((i*.5,s*.65,.4),(.29,.02,.24),STEEL)


def _plant(m):
    m.box((0,0,1),(5,3,2),None)
    m.box((-1.95,0,3.75),(.26,.26,3.5),None)
    m.box((0,0,1),(5,3,1.72),STEEL,.07,.28,2)
    for s in SIDES:
        m.box((s*1.2,0,.075),(.5,2.7,.15),TRIM)
        m.pipe((s*1.1,0,1.93),.8,.14,2,TRIM)
        m.pipe((s*1.1,0,1.995),.63,.01,2,STEEL)
        for i in range(7):
            m.box((0,s*1.52,.4+i*.19),(4.2,.04,.085),TRIM,.01)
    m.pipe((-1.95,0,3.64),.13,3.56,2,STEEL)
    m.pipe((-1.95,0,5.46),.13,.08,2,AMBER)
    for z in (3.2,4.5):
        m.box((-1.95,0,z),(.22,2,.15),TRIM,.02)


def _conduit(m):
    for s in SIDES:
        for mat in (None,STEEL):
            m.box((s*1.6,0,.62),(.8,1,1.24),mat,.03 if mat else 0,.15,2)
        for z in (.66,.96):
            m.box((s*1.6,0,z),(.82,1.02,.13),AMBER,.012,.15,2)
    m.box((0,0,.29),(2.4,.8,.5),None)
    for i in range(-2,3):
        m.pipe((0,i*.17,.19),.08,2.4,0,STEEL if i else CYAN)
        m.pipe((0,i*.17,.36),.08,2.4,0,TRIM)
    for x in (-.8,.8):
        m.box((x,0,.28),(.11,.9,.48),STEEL,.015)


def _mark(m):
    for i in range(48):
        sector = [(r*cos(j*tau/48),r*sin(j*tau/48)) for j,r in
                  ((i,6),(i+1,6),(i+1,5.69),(i,5.69))]
        m.prism((0,0,.005),sector,.01,TRIM,axis=2)
    for s in SIDES:
        m.box((1.5*s,0,.005),(.7,5,.01),TRIM)
        for t in SIDES:
            for k in range(3):
                m.box(((4.8+.45*k)*s,5*t,.005),(.26,1.4,.01),AMBER)
    m.box((0,0,.005),(2.3,.68,.01),TRIM)


if __name__ == "__main__":
    assets = {
        "Detail_Lamp": (_lamp,(3,.82,0,.4,1)),
        "Detail_Mast": (_mast,(3,.8,0,5.8,2)),
        "Detail_Beam": (_beam,(8,.5,0,.64,1)),
        "Detail_Duct": (_duct,(8,1.4,0,.8,1)),
        "Detail_Plant": (_plant,(5,3.08,0,5.5,2)),
        "Detail_Conduit": (_conduit,(4.02,1.02,0,1.24,3)),
        "Detail_Helipad": (_mark,(12,12,0,.01,0)),
    }
    export_set(assets,[(-8,-6,0),(-8,-3,0),(0,7,0),(0,9,0),(9,1,0),(9,-3,0),(0,0,0)],
               OUTPUT.parent / "Dressing","cyber_dressing.blend")
