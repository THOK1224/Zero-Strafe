"""Sector-01 地标套件。门框和可切换的屏障分别导出。"""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from build_cyber_kit_a import _materials, _export, _check, SIDES, STEEL, CONCRETE, TRIM, GLASS, CYAN, AMBER

OUTPUT = Path(__file__).resolve().parents[2] / "RawAssets/Environments/CyberHub/KitB"


def _core(m):
    # 两个锥台悬在磁环之间，交错的暗面保留发光晶体的轮廓。
    for s in SIDES:
        m.pipe((0,0,14.5+s*3.18),4.24,6.14,2,CYAN)
    for v in m.body.verts:
        if abs(v.co.z-14.5)>4:
            v.co.x *= .09
            v.co.y *= .09
    m.body.normal_update()
    for face in m.body.faces:
        if face.normal.x*face.normal.y<0:
            face.material_index = TRIM
    m.pipe((0,0,14.5),4.32,.22,2,AMBER)
    for z, radius, h, mat in ((1,8,2,STEEL), (2.25,7.2,.5,TRIM), (2.7,6.6,.4,CYAN),
                               (3.4,6,1,STEEL), (14.95,4.9,22.1,GLASS), (26.5,6.5,1,STEEL),
                               (27.2,7,.4,AMBER), (28,7.7,1.2,TRIM), (29.3,6,1.4,STEEL)):
        m.pipe((0,0,z),radius,h,2,mat)
        if z in (1,14.95,28):
            m.pipe((0,0,z),radius,h,2,None)
    for z in (5, 7, 22, 24):
        m.pipe((0,0,z),5.7,.34,2,TRIM)
        m.pipe((0,0,z+.28),5.45,.18,2,CYAN)
    for s in SIDES:
        for t in SIDES:
            for x, y in ((6.38,2.64),(2.64,6.38)):
                m.box((s*x,t*y,15), (1.7,1.7,26), STEEL, .095, .35, 2)
                m.box((s*x,t*y,15), (1.7,1.7,26), None, cut=.35, axis=2)
                for z in (6,15,24):
                    m.box((s*x,t*y,z), (1.93,1.93,1.35), CONCRETE, .05, .37, 2)
                for z in (10.5,19.5):
                    m.box((s*(x+.88),t*y,z), (.06,.35,7.5), CYAN)
                    m.box((s*x,t*(y+.88),z), (.35,.06,7.5), CYAN)


def _bridge(m):
    for z in (0,6):
        for mat in (None,STEEL):
            m.box((0,0,z-.20), (16,8,.40) if mat is None else (16,7.9,.40), mat)
        for s in SIDES:
            m.box((0,s*3.9,z+.55), (16,.2,1.1), None)
            m.box((0,s*3.9,z+.49), (16,.1,.98), GLASS, .018)
            m.box((0,s*3.9,z+1.04), (16,.2,.12), TRIM, .018)
            m.box((0,s*3.965,z+.88), (16,.03,.06), CYAN)
            for i in range(-3,4):
                m.box((i*2,s*3.9,z+.49), (.16,.2,.98), STEEL, .012)
                m.box((i*2,s*3.975,z-.2), (.38,.05,.15), AMBER)
            for i in range(-7,8):
                m.box((i,s*3.97,z-.08), (.55,.04,.04), TRIM)
    for x in (-7.8,-4,0,4,7.8):
        for s in SIDES:
            m.box((x,s*3.9,3.35), (.38,.2,4.5), STEEL, .026)
            m.box((x,s*3.9,3.35), (.38,.2,4.5), None)
            m.box((x,s*3.78,3.35), (.12,.04,4.15), CYAN)


def _gate(m):
    for s in SIDES:
        for mat in (None,STEEL):
            m.box((s*10,0,2.5), (4,2 if mat is None else 1.8,5), mat, .055 if mat else 0)
        for side in SIDES:
            m.box((s*10,side*.93,2.5), (3.6,.06,4.7), TRIM, .02, .48)
            for i in range(5):
                m.box((s*(8.52+i*.33),side*.98,2.5), (.16,.04,3.8), AMBER if i==0 else GLASS)
    for mat in (None,STEEL):
        m.box((0,0,5.5), (24,2 if mat is None else 1.96,1), mat, .05 if mat else 0)
    for s in SIDES:
        m.box((0,s*.99,5.5), (15.75,.02,.14), CYAN)
        for t in SIDES:
            for i in range(5):
                m.prism((t*(8.7+.55*i),s*.99,5.5), [(-.31,-.29),(-.05,-.29),(.31,.29),(.05,.29)], .02, AMBER)


def _screen(m):
    m.box((0,0,2.5), (16,.1,5), None)
    m.box((0,0,2.5), (16,.05,5), GLASS, .01)
    for i in range(16):
        for s in SIDES:
            m.box((0,s*.0375,.1+i*.32), (15.94,.025,.028), AMBER)
    for s in SIDES:
        m.box((s*7.96,0,2.5), (.08,.1,5), CYAN)


def _skyline(m, tall):
    h = 84 if tall else 60
    m.box((0,0,h*.38), (15.9,15.9,h*.76), STEEL, cut=2, axis=2)
    m.box((0,0,h*.85), (11,11,h*.18), STEEL, cut=1, axis=2)
    m.box((0,0,h*.97), (3,3,h*.06), STEEL)
    m.box((0,0,h*.938), (10,10,.14), AMBER, cut=1, axis=2)
    m.box((0,0,h*.764), (13,13,.2), TRIM, cut=1, axis=2)
    for s in SIDES:
        for i in range(9):
            z = (i+1)*h*.077
            m.box(((i%3-1)*1.5,s*7.975,z), (7+i%4,.05,.20), CYAN if tall else AMBER)
            m.box((s*7.975,0,z), (.05,10,.18), AMBER if i%3==0 else TRIM)
        if tall:
            m.box((s*5,0,42), (1.4,4,83.9), CONCRETE)
            m.box((s*5.75,0,70), (.1,1.2,22), CYAN)
        else:
            m.box((0,s*6,25.05), (7,3,50), CONCRETE)
            m.box((0,s*7.65,47.5), (5,.3,4), STEEL)


def _sign(m):
    m.box((0,0,2), (8,.4,4), None)
    m.box((0,0,2), (7.6,.012,3.6), 6, cut=.18)
    for s in SIDES:
        m.box((0,0,2+s*1.9), (8,.4,.2), STEEL, .025)
        m.box((s*3.9,0,2), (.2,.3,3.6), TRIM, .02)
        for t in SIDES:
            m.box((s*3.35,0,2+t*1.755), (1,.28,.09), CYAN, .008)
            for i in range(4):
                m.box((s*(3.9-.12*i),0,2+t*1.63), (.065,.38,.13), AMBER)


def _terminal(m):
    m.box((0,0,1), (1.2,.8,2), None)
    m.box((0,0,.15), (1.2,.8,.3), STEEL, .025, .14, 2)
    m.box((0,0,.7), (.64,.48,.95), TRIM, .02, .08, 2)
    m.box((0,0,1.51), (1.1,.65,.98), STEEL, .025, .12)
    for s in SIDES:
        m.box((0,s*.34,1.54), (.92,.03,.68), GLASS, cut=.08)
        for i in range(4):
            m.box((0,s*.37,1.37+i*.115), (.31+i*.105,.03,.052), CYAN)
        m.box((0,s*.25,.75), (.11,.02,.52), AMBER)


ASSETS = {
    "Hero_CoreTower": (_core, (16,16,0,30,11)),
    "Hero_SkyBridge_16m": (_bridge, (16,8,-.4,7.1,16)),
    "Hero_ExtensionGate": (_gate, (24,2,0,6,3)),
    "Hero_LockScreen": (_screen, (16,.1,0,5,1)),
    "Hero_Skyline_A": (lambda m: _skyline(m,False), (16,16,0,60,0)),
    "Hero_Skyline_B": (lambda m: _skyline(m,True), (16,16,0,84,0)),
    "Prop_HoloBillboard": (_sign, (8,.4,0,4,1)),
    "Prop_DataTerminal": (_terminal, (1.2,.8,0,2,1)),
}


def export_set(assets, points, output, filename):
    """导出一套模块，并逐件在空场景回读。"""
    assert bpy.app.background
    bpy.ops.wm.read_factory_settings(use_empty=True)
    output.mkdir(parents=True, exist_ok=True)
    mats = _materials()
    mats.append(bpy.data.materials.new("M_Cyber_HoloScreen"))
    # 原件和碰撞留在原点，打开源文件时只展示错开摆放的链接副本。
    originals = bpy.data.collections.new(output.name + " | FBX")
    bpy.context.scene.collection.children.link(originals)
    for (key, (builder, _)), pos in zip(assets.items(), points, strict=True):
        main = _export(key, builder, mats, output)
        parts = [o for o in bpy.context.scene.collection.objects if o == main or o.name.startswith("UCX_"+main.name+"_")]
        for obj in parts:
            originals.objects.link(obj)
            bpy.context.scene.collection.objects.unlink(obj)
        display = bpy.data.objects.new(key, main.data)
        bpy.context.scene.collection.objects.link(display)
        display.location = pos
    originals.hide_render = originals.hide_viewport = True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.shading.color_type = 'MATERIAL'
                space.region_3d.view_location = (0,7,24) if output == OUTPUT else (0,0,2)
                space.region_3d.view_distance = 95 if output == OUTPUT else 28
                space.region_3d.view_rotation = Vector((.45,-1,.55)).to_track_quat('Z','Y')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output / filename))
    specs = {key: spec for key, (_,spec) in assets.items()}
    for key in assets:
        _check(key, output, specs)


def build_kit():
    """导出地标及屏障。"""
    points = [(0,0,0),(-21,-4,.4),(24,0,0),(24,0,0),(-17,23,0),(9,24,0),(7,-12,0),(-3,-12,0)]
    export_set(ASSETS, points, OUTPUT, "cyber_kit_b.blend")
    print("RESULT: PASS (Kit B)")


if __name__ == "__main__":
    build_kit()
