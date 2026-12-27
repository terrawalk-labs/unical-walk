"""Estimated profiles from field photographs, in local metres."""
from mathutils import Vector
from kits.south_entrance import _add_box_between as beam
from kits.details import tube

UP = Vector((0, 0, 1))


def suspended_hall(bm, footprint, base, roof):
    # 29B spans the road between two end walls. The underside rises
    # towards the eastern glazing with a short level lip at either end.
    west_n, west_s, east_s, east_n = [Vector((*p, 0)) for p in footprint]
    def point(u, v, h):
        return west_s.lerp(east_s, u).lerp(west_n.lerp(east_n, u), v) + UP*h

    profile = [(0, base), (.13, base), (.88, base+2.9), (1, base+2.9),
               (1, base+4.4), (0, base+4.4)]
    rings = [[bm.verts.new(point(u, v, z)) for u,z in profile] for v in (0,1)]
    for ring in rings:
        bm.faces.new(ring).material_index = 7
    for i in range(len(profile)):
        bm.faces.new([rings[0][i-1],rings[0][i],rings[1][i],rings[1][i-1]]).material_index = 7
    for i in range(25):
        beam(bm,point(.13,i/24,base),point(.88,i/24,base+2.9),.041,.055,7)
    for u in (0,1):
        inset = .012 if u == 0 else .988
        def bar(v0, v1, z, width, height, mat, depth=u):
            beam(bm,point(depth,v0,z),point(depth,v1,z),width,height,mat)
        low, high = base+4.4, roof-.84
        bar(0,1,(low+high)/2,.12,high-low,10,inset)
        bar(0,1,roof-.26,.55,1.16,7)
        for i in range(25):
            v = i/24
            w = .11 if i%3 else .22
            beam(bm,point(u,v,low),point(u,v,high),w,.32,7)
        for i in range(5):
            bar(0,1,low+(high-low)*i/4,.24,.085,7)
        for v in (.015,.985):
            beam(bm,point(u,v,low),point(u,v,high),.65,.6,7)


def escape_stair(bm, floors, start, end, grade):
    # Single open flight at the tower wall, leaving the central path clear.
    a,b = Vector((*start,grade)),Vector((*end,grade))
    along = (b-a).normalized()
    out = Vector((along.y,-along.x,0))
    foot = a+along*2.6+out*1.14
    landing = foot+along*4.86+UP*3.06
    for i in range(18):
        p = foot.lerp(landing,(i+.5)/18)
        beam(floors,p-out*.73,p+out*.73,.276,.055,1)
    beam(floors,landing,landing+along*1.65,1.53,.1,1)
    for side in (-1,1):
        p,q = (pt+out*(side*.73) for pt in (foot,landing))
        beam(bm,p-UP*.09,q-UP*.09,.085,.19,7)
        for i in range(5):
            t = p.lerp(q,i/4)
            beam(bm,t-UP*.1,t+UP, .051,.051,7)
        r = q+along*1.59
        beam(bm,r-UP*3.32,r+UP,.095,.095,7)
        for h in (.48,1):
            tube(bm,p+UP*h,q+UP*h,.032,7)
            tube(bm,q+UP*h,r+UP*h,.032,7)
    for h in (.48,1):
        t = landing+along*1.59+UP*h
        tube(bm,t-out*.73,t+out*.73,.032,7)


def curtain_wall(bm, fp, sill, roof, glass, steel):
    # Separate framing avoids the old wallpaper grid crossing floor edges.
    for a,b in zip(fp,fp[1:]+fp[:1]):
        p,q = Vector((*a,sill)),Vector((*b,sill))
        height = roof-sill
        cols, rows = max(1,round((q-p).length/1.39)),max(1,round(height/1.52))
        beam(bm,p+UP*height/2,q+UP*height/2,.12,height,glass)
        for i in range(cols+1):
            t = p.lerp(q,i/cols)
            beam(bm,t,t+UP*height,.07,.17,steel)
        for i in range(rows+1):
            rise = UP*(height*i/rows)
            beam(bm,p+rise,q+rise,.18,.07,steel)


def folded_roof(bm,fp,z,glass,steel):
    a,b,c,d = [Vector((*p,z)) for p in fp]
    for i in range(4):
        u,v = i/4,(i+1)/4
        low,high = (.95,.38) if i%2==0 else (.38,.95)
        p,q = a.lerp(b,u),d.lerp(c,u)
        r,s = a.lerp(b,v),d.lerp(c,v)
        bm.faces.new([bm.verts.new(t) for t in (p+UP*low,q+UP*low,s+UP*high,r+UP*high)]).material_index = steel
        for x,y in ((p,r),(q,s)):
            bm.faces.new([bm.verts.new(t) for t in (x,y,y+UP*high,x+UP*low)]).material_index = glass
            beam(bm,x+UP*low,y+UP*high,.42,.18,steel)
        beam(bm,p+UP*low,q+UP*low,.18,.14,steel)
    for x,y in ((a,d),(b,c)):
        beam(bm,x+UP*.475,y+UP*.475,.12,.95,glass)
