"""Procedural Ponte Pietro Bucci generator matched to real UniCal photos:
- NO invented black overhead steel portals
- Alternating light concrete & metallic-grate pedestrian deck sections
- Low brick-red terracotta parapet walls + light steel safety handrail
- Slender silver multi-globe / floodlight masts along deck sides
- Iconic international flagpoles lining both South & North approaches
- Lower vehicular/service deck, diagonal steel trusses & deep concrete piers
"""
from __future__ import annotations

from kits.details import tube, flag
import bmesh
import bpy
import math
from mathutils import Matrix, Vector
from kits.materials import apply_box_uv


def _add_box_between(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, sx: float, sy: float, mat_idx: int) -> None:
    vec = p1 - p0
    length = vec.length
    if length < 1e-4:
        return
    mid = (p0 + p1) * 0.5
    z_axis = vec.normalized()
    up_ref = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
    x_axis = up_ref.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot = Matrix((
        (x_axis.x, y_axis.x, z_axis.x, mid.x),
        (x_axis.y, y_axis.y, z_axis.y, mid.y),
        (x_axis.z, y_axis.z, z_axis.z, mid.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=rot @ Matrix.Diagonal((sx, sy, length, 1.0)))
    verts = set(res["verts"])
    for f in {face for vert in verts for face in vert.link_faces}:
        f.material_index = mat_idx


def _add_oriented_box(bm: bmesh.types.BMesh, center: Vector, fwd: Vector, right: Vector, up: Vector, w: float, l: float, h: float, mat_idx: int) -> None:
    rot = Matrix((
        (right.x, fwd.x, up.x, center.x),
        (right.y, fwd.y, up.y, center.y),
        (right.z, fwd.z, up.z, center.z),
        (0.0, 0.0, 0.0, 1.0),
    ))
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=rot @ Matrix.Diagonal((w, l, h, 1.0)))
    verts = set(res["verts"])
    for f in {face for vert in verts for face in vert.link_faces}:
        f.material_index = mat_idx


def _add_cyl(bm: bmesh.types.BMesh, base: Vector, r0: float, r1: float, h: float, segs: int, mat_idx: int) -> None:
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=h,
        matrix=Matrix.Translation(base + Vector((0, 0, h * 0.5))),
    )
    verts = set(res["verts"])
    for f in {face for vert in verts for face in vert.link_faces}:
        f.material_index = mat_idx


def build_ponte_bucci(
    bridge_data: dict,
    mats: dict,
    collection: bpy.types.Collection,
    entrances=(),
    wall_out: list | None = None,
) -> list[bpy.types.Object]:
    profile = bridge_data["profile"]
    width = float(bridge_data["width_m"])
    half_w = width * 0.5
    lower_drop = float(bridge_data["lower_height_m"])
    axis = Vector((bridge_data["axis"][0], bridge_data["axis"][1], 0.0)).normalized()
    right = Vector((axis.y, -axis.x, 0.0)).normalized()
    up = Vector((0.0, 0.0, 1.0))

    mat_list = [
        mats["paving"],           # 0 concrete deck paving
        mats["bridge_grate"],     # 1 metallic pedestrian grate spans
        mats["asphalt"],          # 2 lower vehicular deck
        mats["concrete"],         # 3 concrete piers & structural slab
        mats["cubo_terracotta"],  # 4 low brick-red masonry walls / approach parapets
        mats["steel_silver"],     # 5 galvanized guardrail W-beam & multi-lamp masts
        mats["steel_dark"],       # 6 dark steel posts, top rail & lower trusses
        mats["lamp_globe"],       # 7 floodlight / walkway LED fixtures
        mats["wood_bench"],       # 8 dark green campus benches
        mats["flag_red"],         # 9
        mats["flag_blue"],        # 10
        mats["flag_green"],       # 11
        mats["flag_gold"],        # 12
        mats["parapet_mesh"],     # 13 real white grid-mesh parapet infill!
        mats["skybridge_glass"],  # 14 real glazed steel curtain-wall skybridges!
        mats["resin"], mats["marking_white"], mats["sidewalk_pink"],    # 15 pink/terracotta sidewalks beside asphalt
    ]

    bm = bmesh.new()
    bm_lower = bmesh.new()
    deck_thick = 0.65
    lower_w = width * 0.86
    half_lw = lower_w * 0.5
    lower_thick = 0.55

    def _add_wall(p0: Vector, p1: Vector, z0: float, z1: float, pad: float = 0.10) -> None:
        if wall_out is None:
            return
        wall_out.append([
            round(float(p0.x), 2), round(float(p0.y), 2),
            round(float(p1.x), 2), round(float(p1.y), 2),
            round(float(z0), 2), round(float(z1), 2),
            round(float(pad), 2),
        ])

    # 4 walkable side stairways connecting Ponte Scoperto <-> Ponte Coperto in clear gaps between Cubi
    stair_spots = {14: -1.0, 35: -1.0, 53: -1.0, 71: -1.0}
    lower_indices: list[int] = []

    for i in range(len(profile) - 1):
        p0 = profile[i]
        p1 = profile[i + 1]
        c0 = Vector((p0["x"], p0["y"], p0["deck_z"]))
        c1 = Vector((p1["x"], p1["y"], p1["deck_z"]))
        seg_len = (c1 - c0).length
        mid = (c0 + c1) * 0.5
        fwd3 = (c1 - c0).normalized()

        _add_oriented_box(bm, mid - up * (deck_thick * 0.5), fwd3, right, up, width, seg_len + 0.05, deck_thick, 3)

        # Approximate international pennant sequence, separate from the three civic flags.
        if i < 4:
            for j, stripes in enumerate(((10,16,9),(11,16,9),(10,12,9),(9,16,10))):
                for sign in (-1,1):
                    foot = c0.lerp(c1,(j+.5)/4)+right*(sign*(half_w-.18))
                    flag(bm,foot,foot+up*4.5,axis,-right,up,stripes,.77)
        # Authentic Ponte Pietro Bucci deck: alternating concrete+pink-sidewalks & galvanized steel grating
        is_grate = i >= 5 and i % 5 in (2, 3)
        if is_grate:
            _add_oriented_box(bm, mid + up * 0.03, fwd3, right, up, width - 0.9, seg_len + 0.04, 0.06, 1)
        else:
            _add_oriented_box(bm, mid + up * 0.03, fwd3, right, up, width - 3.0, seg_len + 0.04, 0.06, 0)
            for side in (-1.0, 1.0):
                _add_oriented_box(bm, mid + right * (side * (half_w - 0.95)) + up * 0.045, fwd3, right, up, 1.35, seg_len + 0.04, 0.09, 17)

        # REAL Mapillary railing system (mly_625806582802185.jpg):
        # Skip railing on the open stair-entry segment so Omino walks straight onto the side stairs!
        for side in (-1.0, 1.0):
            if stair_spots.get(i) == side:
                continue
            # Cut an opening only across the walkway to each lobby.
            spans = [(p0["s"],p1["s"]-3 if side==1 and i==len(profile)-2 else p1["s"])]
            for entry in entrances:
                station, offset, door_width, reach = entry["opening"]
                if side*offset <= 0:
                    continue
                lo, hi = station-door_width/2, station+door_width/2
                spans = [(a,b) for left,right_end in spans
                         for a,b in ((left,min(lo,right_end)),(max(left,hi),right_end))
                         if b-a > .05]
            for a,b in spans:
                start = c0.lerp(c1, (a-p0["s"])/(p1["s"]-p0["s"]))
                end = c0.lerp(c1, (b-p0["s"])/(p1["s"]-p0["s"]))
                center = (start+end)*.5
                length = (end-start).length
                edge_off = right * (side * (half_w - 0.22))
                if i < 4:
                    _add_oriented_box(bm, center + edge_off + up * 0.39, fwd3, right, up, 0.32, length + 0.04, 0.78, 4)
                    _add_box_between(bm, start + edge_off + up*.8, end + edge_off + up*.8, .36, .07, 3)
                    _add_wall(start + edge_off, end + edge_off, min(start.z, end.z) - 0.6, max(start.z, end.z) + 1.4, pad=0.14)
                    continue
                # White grid-mesh parapet panel
                _add_oriented_box(bm, center + edge_off + up * 0.54, fwd3, right, up, 0.14, length + 0.04, 0.92, 13)
                # Dark steel top cap rail & vertical posts
                _add_box_between(bm, start + edge_off + up * 1.04, end + edge_off + up * 1.04, 0.14, 0.10, 6)
                _add_box_between(bm, start + edge_off, start + edge_off + up * 1.08, 0.12, 0.12, 6)
                # Solid railing collider so player never walks through parapet or falls off Ponte Bucci!
                _add_wall(start + edge_off, end + edge_off, min(start.z, end.z) - 0.6, max(start.z, end.z) + 1.4, pad=0.10)
                # Inner galvanized highway W-beam guardrail (exact Mapillary detail!)
                w_off = right * (side * (half_w - 0.42))
                _add_oriented_box(bm, center + w_off + up * 0.44, fwd3, right, up, 0.12, length + 0.04, 0.28, 5)
                # Mounted low walkway LED fixture every segment midpoint
                if i % 2 == 0:
                    l_off = right * (side * (half_w - 0.34))
                    _add_oriented_box(bm, center + l_off + up * 0.80, fwd3, right, up, 0.14, 0.58, 0.12, 7)

        if i < 3:
            # Solid shoulders until the covered level has headroom.
            _add_oriented_box(bm, mid-up*2.35, fwd3, right, up, width-.15, seg_len+.05, 4.5, 4)
        if p0["s"] >= 60 and min(c0.z-p0["ground_z"], c1.z-p1["ground_z"]) >= lower_drop:
            lower_indices.append(i)
            lm0 = c0 - up * lower_drop
            lm1 = c1 - up * lower_drop
            lmid = (lm0 + lm1) * 0.5
            # Red resin lane, drainage grates and the folded soffit above the covered walk.
            _add_oriented_box(bm_lower, lmid-up*lower_thick/2, fwd3, right, up, lower_w, seg_len+.04, lower_thick, 3)
            _add_oriented_box(bm_lower, lmid+up*.03, fwd3, right, up, lower_w-2.4, seg_len+.03, .06, 15)
            _add_box_between(bm,c0-up*1.8,c1-up*1.8,.11,.08,7)
            for side in (-1,1):
                out = right*side
                _add_oriented_box(bm_lower,lmid+out*(half_lw-.6)+up*.03,fwd3,right,up,1.2,seg_len+.02,.06,1)
                _add_oriented_box(bm_lower,lmid+out*(half_lw-1.2)+up*.062,fwd3,right,up,.10,seg_len,.004,16)
                offset = out*.245-up*1.71
                tube(bm,c0+offset,c1+offset,.178,6)
                inner, outer = out*.22-up*1.59, out*(half_w-.3)-up*deck_thick
                span = outer-inner
                normal = (up*abs(span.dot(right))-out*span.z).normalized()
                _add_oriented_box(bm,mid+(inner+outer)/2,fwd3,span.normalized()*side,normal,span.length,seg_len+.01,.06,16)
                for j in range(4):
                    origin = c0.lerp(c1,j/4)-up*.08
                    tube(bm,origin+inner,origin+outer,.068,6)
                u0,u1 = c0+outer,c1+outer
                l0,l1 = [v+out*(half_lw-.09) for v in (lm0,lm1)]
                _add_box_between(bm,u0,u1,.20,.22,6)
                _add_box_between(bm,l0,l1,.22,.24,6)
                _add_box_between(bm,u0,l0,.18,.18,6)
                if stair_spots.get(i) != side and stair_spots.get(i - 1) != side:
                    if side==1 and p0["s"]<790.1 and p1["s"]>792.3 and any(e["name"]=="30B" for e in entrances):
                        # Preserve both rail ends around the covered passage.
                        for a,b in [(l0,l0.lerp(l1,(790.1-p0["s"])/(p1["s"]-p0["s"]))),
                                    (l0.lerp(l1,(792.3-p0["s"])/(p1["s"]-p0["s"])),l1)]:
                            _add_box_between(bm,a+up*.61,b+up*.61,.07,1.02,13)
                            _add_box_between(bm,a+up*1.16,b+up*1.16,.11,.08,6)
                            _add_wall(a,b,min(a.z,b.z)-.6,max(a.z,b.z)+1.4,pad=.1)
                        continue
                    _add_box_between(bm,l0+up*.61,l1+up*.61,.07,1.02,13)
                    _add_box_between(bm,l0+up*1.16,l1+up*1.16,.11,.08,6)
                    for j in range(1,5):
                        foot = l0.lerp(l1,j/5)
                        _add_box_between(bm,foot,foot+up*1.16,.062,.062,6)
                    _add_wall(l0, l1, min(l0.z, l1.z)-.6, max(l0.z, l1.z)+1.4, pad=.1)

    # Short transverse catwalks seen from the 3B entrance.
    for entry in entrances:
        station, offset, door_width, reach = entry["opening"]
        side = 1 if offset > 0 else -1
        root = Vector((*bridge_data["start"],entry["lobby_z"])) + axis*station
        for sign in (-1,1):
            center = root + right*(side*(half_w+reach/2)) + axis*(sign*(door_width/2+.1))
            _add_oriented_box(bm,center+up*.54,axis,right,up,reach,.1,1,13)
            _add_oriented_box(bm,center+up*1.07,axis,right,up,reach,.14,.08,6)
            p_a = root + right*(side*half_w) + axis*(sign*(door_width/2+.1))
            p_b = root + right*(side*(half_w+reach)) + axis*(sign*(door_width/2+.1))
            if reach > 1:
                for a,b in ((p_a,p_b),(p_b,p_a)):
                    tube(bm,a,a+up*3.1,.055,6)
                    tube(bm,a+up*2.35,(a+b)*.5+up*3.1,.063,6)
                _add_box_between(bm,p_a+up*3.1,p_b+up*3.1,.14,.12,6)
                if sign==1:
                    _add_oriented_box(bm,center+up*3.22-axis*(door_width/2+.1),axis,right,up,reach,door_width+.4,.12,16)
            _add_wall(p_a, p_b, entry["lobby_z"] - 0.6, entry["lobby_z"] + 1.4, pad=0.08)

    # Smooth sloped entry/exit ramps connecting Ponte_Bucci_Coperto cleanly down to ground/service roads
    if lower_indices:
        for seg_idx, ramp_dir, sign in ((lower_indices[0], -axis, 0), (lower_indices[-1] + 1, axis, 1)):
            ep = profile[min(seg_idx, len(profile) - 1)]
            start_pt = Vector((ep["x"], ep["y"], ep["deck_z"] - lower_drop))
            # Slope gently down to terrain over 18 m
            end_xy = start_pt + ramp_dir * 18.0
            ground = profile[min(len(profile)-1, seg_idx + (1 if sign else -1))]["ground_z"]
            end_pt = Vector((end_xy.x, end_xy.y, ground + 0.08))
            steps = 3
            for s_i in range(steps):
                u0, u1 = s_i / steps, (s_i + 1) / steps
                r0 = start_pt.lerp(end_pt, u0)
                r1 = start_pt.lerp(end_pt, u1)
                rmid = (r0 + r1) * 0.5
                rl = (r1 - r0).length
                rfwd = (r1 - r0).normalized()
                _add_oriented_box(bm_lower, rmid - up * 0.28, rfwd, right, up, lower_w * 0.9, rl + 0.12, 0.56, 3)
                _add_oriented_box(bm_lower, rmid + up * 0.03, rfwd, right, up, lower_w * 0.9 - 1.2, rl + 0.10, 0.06, 2)

    # Build 4 walkable 3-level side stairways connecting Ponte Scoperto <-> Ponte Coperto <-> Piano Terra!
    for si, side in stair_spots.items():
        if si < 1 or si >= len(profile) - 3:
            continue
        p_top = profile[si]
        p_mid = profile[si + 1]
        p_gnd = profile[si + 2]
        if p_mid["deck_z"] - lower_drop <= p_mid["ground_z"] + 0.50:
            continue
        stair_w = 2.0
        off_out = right * (side * (half_w + stair_w * 0.5 - 0.05))
        c_top = Vector((p_top["x"], p_top["y"], p_top["deck_z"]))
        c_mid = Vector((p_mid["x"], p_mid["y"], p_mid["deck_z"]))
        c_gnd = Vector((p_gnd["x"], p_gnd["y"], p_gnd["ground_z"] + 0.08))
        top_land = c_top + off_out
        mid_land = c_mid + off_out - up * lower_drop
        gnd_land = c_gnd + off_out

        # Top landing (Ponte Scoperto) + Mid landing (Ponte Coperto) + Ground landing (Piano Terra)
        _add_oriented_box(bm, top_land - up * 0.18, axis, right, up, stair_w + 0.5, 3.0, 0.36, 3)
        _add_oriented_box(bm, top_land + up * 0.02, axis, right, up, stair_w + 0.4, 2.9, 0.05, 0)
        _add_oriented_box(bm, mid_land - up * 0.18, axis, right, up, stair_w + 1.4, 3.4, 0.36, 3)
        _add_oriented_box(bm, mid_land + up * 0.02, axis, right, up, stair_w + 1.3, 3.3, 0.05, 0)
        _add_oriented_box(bm, gnd_land - up * 0.35, axis, right, up, stair_w + 0.8, 3.0, 0.72, 3)
        _add_oriented_box(bm, gnd_land + up * 0.02, axis, right, up, stair_w + 0.7, 2.9, 0.05, 0)

        # Flight 1: Ponte Scoperto -> Ponte Coperto
        for fp0, fp1 in (
            (top_land + axis * 1.4, mid_land - axis * 1.5),
            (mid_land + axis * 1.5, gnd_land - axis * 1.4),
        ):
            if (fp1 - fp0).length < 1.5:
                continue
            # Open steel flights. Keep the tread rise below the controller step.
            count = max(2,math.ceil(abs(fp1.z-fp0.z)/.167))
            run = abs((fp1-fp0).dot(axis))/count
            for j in range(count):
                p = fp0.lerp(fp1,(j+.5)/count)
                _add_oriented_box(bm,p,axis,right,up,stair_w,run+.012,.06,1)
            for rside in (-1.0, 1.0):
                roff = right * (rside * (stair_w * 0.5 - 0.08))
                a,b = fp0+roff,fp1+roff
                _add_box_between(bm,a-up*.09,b-up*.09,.1,.23,16)
                for h in (.33,.65,1):
                    tube(bm,a+up*h,b+up*h,.027,16)
                for j in range(9):
                    p = a.lerp(b,j/8)
                    _add_box_between(bm,p,p+up,.05,.05,16)
                _add_wall(fp0 + roff, fp1 + roff, min(fp0.z, fp1.z) - 1.2, max(fp0.z, fp1.z) + 1.4, pad=0.08)
        # Outer rail on top landing & support pier under mid landing
        o_rail = right * (side * (stair_w * 0.5 - 0.06))
        _add_box_between(bm, top_land + o_rail - axis * 1.4 + up * 0.96, top_land + o_rail + axis * 1.4 + up * 0.96, 0.07, 0.07, 6)
        _add_wall(top_land + o_rail - axis * 1.4, top_land + o_rail + axis * 1.4, top_land.z - 0.6, top_land.z + 1.4, pad=0.08)
        pier_h = max(1.0, mid_land.z - p_mid["ground_z"] + 1.5)
        _add_oriented_box(bm, mid_land - up * (pier_h * 0.5), axis, right, up, 0.65, 0.65, pier_h, 3)

    for i in range(0, len(profile), 2):
        p = profile[i]
        offset = bridge_data.get("pier_offsets", {}).get(str(i), 0)
        if offset is None:
            continue
        if offset:
            neighbour = profile[i+1 if offset > 0 else i-1]
            t = offset/(neighbour["s"]-p["s"])
            p = {k: v+t*(neighbour[k]-v) for k,v in p.items()}
        pier_top_z = p["deck_z"] - lower_drop - lower_thick
        ground_z = p["ground_z"]
        pier_bot_z = ground_z - 4.5
        if any(abs(s-p["s"]) < 9 for s in bridge_data["crossings"]):
            continue
        if pier_top_z - pier_bot_z < 1.2 or p["s"] < 74:
            continue
        height = pier_top_z - pier_bot_z
        _add_oriented_box(bm, Vector((p["x"], p["y"], pier_top_z + 0.25)), axis, right, up, width * 0.92, 1.65, 0.95, 3)
        for side in (-1.0, 1.0):
            col_xy = Vector((p["x"], p["y"], 0.0)) + right * (side * (width * 0.34))
            _add_oriented_box(bm, Vector((col_xy.x, col_xy.y, (pier_top_z + pier_bot_z) * 0.5)), axis, right, up, 1.15, 1.35, height, 3)
            _add_oriented_box(bm, Vector((col_xy.x, col_xy.y, ground_z + 0.4)), axis, right, up, 1.55, 1.75, 2.2, 3)
        if height > 8.0:
            # High cross-beam near upper portion (>6.5 m clear headroom for Piano Terra traffic!)
            beam_z = max(ground_z + 6.6, pier_top_z - 1.2)
            if beam_z < pier_top_z:
                _add_oriented_box(bm, Vector((p["x"], p["y"], beam_z)), axis, right, up, width * 0.72, 0.85, 0.75, 3)

    for i in range(2, len(profile) - 2, 3):
        p = profile[i]
        side = 1.0 if (i // 3) % 2 == 0 else -1.0
        base = Vector((p["x"], p["y"], p["deck_z"] + 0.04)) + right * (side * (half_w - 0.55))
        _add_cyl(bm, base, 0.11, 0.07, 7.6, 8, 5)
        for tier_z in (6.1, 7.0):
            for lside in (-0.38, 0.38):
                arm = base + Vector((0, 0, tier_z)) + right * lside
                _add_box_between(bm, base + Vector((0, 0, tier_z)), arm, 0.05, 0.05, 5)
                _add_oriented_box(bm, arm, axis, right, up, 0.24, 0.24, 0.20, 7)

    # Continuous approach ramp at North end grounded into hillside terrain
    # (South end s=0 now connects FLUSH to the circular Piazza Ingresso Sud in south_entrance.py!)
    for end_idx, end_dir in ((len(profile) - 1, axis),):
        ep = profile[end_idx]
        deck_end = Vector((ep["x"], ep["y"], ep["deck_z"]))
        ground_end = Vector((ep["x"], ep["y"], ep["ground_z"])) + end_dir * 34.0
        # Side flight down from the north landing. Keep the central ramp clear.
        start = deck_end + right*(half_w+3)
        _add_oriented_box(bm,start-axis*1.5-up*.1,axis,right,up,6,3,.32,3)
        _add_oriented_box(bm,ground_end-axis*8,axis,right,up,22,16,.20,3)
        count = max(1, math.ceil((deck_end.z-ground_end.z)/.165))
        for j in range(count):
            a = start.lerp(ground_end+right*(half_w+3)-axis*17,j/count)
            b = start.lerp(ground_end+right*(half_w+3)-axis*17,(j+1)/count)
            _add_oriented_box(bm,a+axis*(8.5/count)-up*.13,axis,right,up,5.8,17/count+.005,.30,3)
            for x in (-2.78,0,2.78):
                post = right*x+up
                tube(bm,a+post,b+post,.035,16)
                if j%4==0:
                    tube(bm,a+right*x,a+post,.035,16)
        # Build sloped concrete & paving ramp connecting Ponte Bucci flush onto ground plaza
        steps = 4
        for s_i in range(steps):
            u0 = s_i / steps
            u1 = (s_i + 1) / steps
            p0r = deck_end.lerp(ground_end, u0)
            p1r = deck_end.lerp(ground_end, u1)
            midr = (p0r + p1r) * 0.5
            seg_l = (p1r - p0r).length
            fwd_r = (p1r - p0r).normalized()
            _add_oriented_box(bm, midr - up * 0.35, fwd_r, right, up, width * (1.0 + u0 * 0.35), seg_l + 0.1, 0.70, 3)
            _add_oriented_box(bm, midr + up * 0.03, fwd_r, right, up, width * (1.0 + u0 * 0.35) - 0.8, seg_l + 0.08, 0.06, 0)
            # Approach terracotta parapet taper
            for side in (-1.0, 1.0):
                if side == 1 and s_i == 0:
                    continue
                off = right * (side * (width * (1.0 + u0 * 0.35) * 0.5 - 0.22))
                _add_oriented_box(bm, midr + off + up * 0.36, fwd_r, right, up, 0.44, seg_l + 0.1, 0.72, 4)
                _add_wall(p0r + off, p1r + off, min(p0r.z, p1r.z) - 0.6, max(p0r.z, p1r.z) + 1.4, pad=0.14)

    # ICONIC glazed steel curtain-wall skybridges spanning between opposing Cubi (mly_625806582802185.jpg!)
    # Positioned ~6.4 m above pedestrian deck so Omino walks cleanly underneath!
    # Central gallery between the two mirrored fronts, near the water kiosk.
    crossings = list(bridge_data["crossings"])
    if not any(abs(s-650)<10 for s in crossings):
        crossings.append(650)
    for station in crossings:
        p = min(profile, key=lambda row: abs(row["s"]-station))
        sc = Vector((p["x"], p["y"], p["deck_z"] + 6.4)) + axis*(station-p["s"])
        span_w = width + 18.0
        # Glazed main body
        _add_oriented_box(bm, sc, axis, right, up, span_w, 8.2, 3.8, 14)
        # Dark steel lower fascia girder & white soffit underside
        _add_oriented_box(bm, sc - up * 2.05, axis, right, up, span_w + 0.4, 8.5, 0.62, 6)
        _add_oriented_box(bm, sc - up * 2.38, axis, right, up, span_w + 0.2, 8.3, 0.14, 3)
        # Top dark steel roof trim
        _add_oriented_box(bm, sc + up * 2.02, axis, right, up, span_w + 0.4, 8.4, 0.32, 6)

    # Real Anfiteatro UniCal (open-air semicircular stage + green bench terraces from photos 12 & 13)
    anfi = bridge_data.get("anfiteatro")
    if anfi and anfi.get("footprint"):
        acx, acy = float(anfi["center"][0]), float(anfi["center"][1])
        az = float(anfi["avg_z"])
        stage_c = Vector((acx, acy, az + 0.35))
        _add_cyl(bm, Vector((acx, acy, az - 0.4)), 8.5, 8.5, 0.9, 20, 0)
        # Raw concrete back stage curved wall
        for k in anfi.get("walls", range(5)):
            ang = math.radians(-50 + k * 25)
            wp = stage_c + right * (math.sin(ang) * 9.0) + axis * (math.cos(ang) * 9.0)
            _add_oriented_box(bm, wp + up * 2.1, axis, right, up, 4.4, 0.65, 4.2, 3)
        # Stepped green bench arcs radiating outward
        for row in range(6):
            rad = 11.5 + row * 2.3
            rz = az + 0.4 + row * 0.55
            for k in anfi["seats"][row] if "seats" in anfi else range(-3, 4):
                ang = math.radians(k * 18)
                bp = Vector((acx, acy, rz)) + right * (math.sin(ang) * rad) - axis * (math.cos(ang) * rad)
                _add_oriented_box(bm, bp, axis, right, up, 3.0, 0.65, 0.48, 8)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Ponte_Pietro_Bucci_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Ponte_Pietro_Bucci", mesh)
    for m in mat_list:
        obj.data.materials.append(m)
    apply_box_uv(obj, scale=0.20)
    collection.objects.link(obj)
    out_objs = [obj]

    if len(bm_lower.faces) > 0:
        bmesh.ops.recalc_face_normals(bm_lower, faces=bm_lower.faces)
        lmesh = bpy.data.meshes.new("Ponte_Bucci_Coperto_Mesh")
        bm_lower.to_mesh(lmesh)
        bm_lower.free()
        lobj = bpy.data.objects.new("Ponte_Bucci_Coperto", lmesh)
        for m in mat_list:
            lobj.data.materials.append(m)
        apply_box_uv(lobj, scale=0.20)
        collection.objects.link(lobj)
        out_objs.append(lobj)
    else:
        bm_lower.free()

    return out_objs
