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
    out = Vector((-along.y,along.x,0))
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


def demacs_passage(bm, floors, building, bridge, walls):
    """Field-photo entry, estimated circulation. Coordinates along the bridge."""
    axis = Vector((*bridge["axis"], 0)).normalized()
    right = Vector((axis.y, -axis.x, 0))
    origin = Vector((*bridge["start"], 0))
    grade = building["ground_max"]+.14
    deck = building["bridge_deck_z"]
    lower = deck-bridge["lower_height_m"]+.06

    def p(u, s, z):
        return origin+right*u+axis*s+UP*z

    def panel(u, s, x, t, lo, hi, mat, depth=.15, solid=False):
        a,b = p(u,s,(lo+hi)/2),p(x,t,(lo+hi)/2)
        beam(bm,a,b,depth,hi-lo,mat)
        if solid:
            walls.append([a.x,a.y,b.x,b.y,lo-.2,hi,depth/2])

    def slab(u,x,s,t,z,mat=2):
        beam(floors,p(u,(s+t)/2,z-.07),p(x,(s+t)/2,z-.07),t-s,.14,mat)

    # Split the east entrance and both western exits at the actual wall plane.
    fp=building["footprint"]
    for i,(a,b) in enumerate(zip(fp,fp[1:]+fp[:1])):
        a,b=[Vector((*q,0))-origin for q in (a,b)]
        u,s,x,t = a.dot(right),a.dot(axis),b.dot(right),b.dot(axis)
        openings={0:(777.7,grade), 12:(777.7,grade), 8:(791.2,lower)}
        if i in (10,11):
            continue
        if i == 12:
            s = 781.01  # continuous west jamb across the shallow return
        if i in openings:
            center,z=openings[i]
            ds=(1 if t>s else -1)*1.13
            panel(u,s,u,center-ds,grade-.7,deck,0,.24,True)
            panel(u,center+ds,u,t,grade-.7,deck,0,.24,True)
            if z>grade:
                panel(u,center-ds,u,center+ds,grade-.7,z-.02,0)
                a0,b0=p(u,center-ds,0),p(u,center+ds,0)
                walls.append([a0.x,a0.y,b0.x,b0.y,grade-1,z-.3,.12])
            panel(u,center-ds,u,center+ds,z+2.55,deck,0)
            for sign in (-1,1):
                edge=center+sign*1.1
                panel(u-.08,edge,u+.08,edge,z,z+2.52,7,.085)
            panel(u,center-1.13,u,center+1.13,z+2.46,z+2.56,7,.22)
        elif i==2:
            panel(u,s,x,t,grade-.8,deck,0,.22,True)
            for start in (781.2,788.25,795.3):
                for h in (.18,3.98,7.78):
                    panel(u+.12,start,u+.12,start+5.9,grade+h,grade+h+2.82,1,.05)
                    panel(u+.14,start,u+.14,start+5.9,grade+h-.06,grade+h,5,.22)
        else:
            panel(u,s,x,t,grade-.75,deck,0,.22,True)
    # Open leaves, transom grille, red plate and steel threshold.
    slab(8.15,28.05,776.25,779.19,grade)
    slab(9,26.2,779.19,784,grade)
    for sign in (-1,1):
        s=777.7+sign*1.04
        panel(26.47,s,27.47,s,grade,grade+2.45,7,.07)
        panel(26.53,s+.05*sign,27.41,s+.05*sign,grade+.24,grade+2.33,8,.028)
        panel(26.48,s+.08*sign,27.45,s+.08*sign,grade+.96,grade+1.04,7,.04)
    panel(27.66,776.59,27.66,778.81,grade+2.56,grade+5.38,8,.04)
    for i in range(17):
        s=776.6+i*.137
        panel(27.7,s,27.72,s,grade+2.56,grade+5.38,6,.018)
    for i in range(21):
        z=grade+2.56+i*.14
        panel(27.71,776.59,27.71,778.81,z,z+.016,6,.02)
    panel(27.76,776.99,27.76,778.41,grade+2.75,grade+3.32,12,.07)
    # Room marker, seen from the courtyard looking west.
    panel(27.65,779.26,27.65,779.86,grade+2.03,grade+2.44,12,.07)
    for i,rows in enumerate([("111","001","111","001","111"),
                             ("111","101","101","101","111"),
                             ("110","101","110","101","110")]):
        for j,row in enumerate(rows):
            for k,bit in enumerate(row):
                if bit=="1":
                    s=779.33+.16*i+.038*k
                    z=grade+2.28-.038*j
                    panel(27.696,s,27.696,s+.04,z,z+.04,7,.018)
    # Post-mounted litter bin to the left of the entrance.
    panel(27.78,775.85,27.78,775.92,grade-.16,grade+.59,6,.08)
    panel(27.78,775.63,27.78,776.14,grade+.32,grade+1.04,6,.31)
    panel(27.94,775.67,27.94,776.10,grade+.38,grade+.91,11,.05)
    panel(27.80,775.62,27.80,776.15,grade+1.04,grade+1.09,6,.41)
    slab(27.45,28.42,776.6,778.8,grade+.025,1)
    # Light walls, protective dado, strip luminaires.
    for s,spans in [(776.32,[(9,27.4)]),(779.12,[(9,23.1),(26,27.4)])]:
        for u,x in spans:
            panel(u,s,x,s,grade,grade+3.2,7,.15,True)
            panel(u,s,x,s,grade,grade+1.05,2,.17)
            panel(u,s,x,s,grade,grade+.12,6,.19)
    panel(9,777.72,27.3,777.72,grade+3.1,grade+3.23,7,2.77)
    for x in range(11,27,3):
        panel(x,777.1,x,778.3,grade+3.04,grade+3.1,7,.35)
    # Enclose the stairwell and the gallery above the service floor.
    panel(9,783.48,26.2,783.48,grade,lower-.14,7,.18,True)
    panel(9,783.48,9.3,783.48,lower-.14,deck,7,.18)
    panel(12.22,783.48,26.2,783.48,lower-.14,deck,7,.18,True)
    panel(26.18,779,26.18,783.48,grade,deck,7,.18,True)
    panel(9.12,780.2,9.12,790,grade,deck,7,.16,True)
    panel(9.12,780.26,23.04,780.26,grade,deck,7,.16,True)
    panel(12.24,783.48,12.24,792.5,grade,deck,7,.16,True)
    panel(8.5,792.51,12.24,792.51,grade,deck,7,.16,True)
    # Two equal flights and a midway rest, discharging onto the covered deck.
    for flight in range(2):
        x=24.2-6.64*flight
        z=grade+(lower-grade)*flight/2
        rise=(lower-grade)/36
        for j in range(18):
            slab(x-(j+1)*.30,x-j*.30,780.7,782.9,z+(j+1)*rise)
        slab(x-6.64,x-5.4,780.7,782.9,z+18*rise)
        for s in (780.69,782.91):
            tube(bm,p(x,s,z+1),p(x-5.4,s,z+18*rise+1),.04,7)
            for j in range(0,19,3):
                a=p(x-.3*j,s,z+j*rise)
                beam(bm,a,a+UP,.05,.05,7)
            a,b=p(x,s,z),p(x-5.4,s,z)
            walls.append([a.x,a.y,b.x,b.y,z-.25,z+18*rise+.1,.05])
    slab(9.4,10.94,780.6,783,lower)
    slab(9.4,12.16,783,790.1,lower)
    slab(3.72,12.16,790.1,792.3,lower)
    for u in (9.4,12.16):
        panel(u,783,u,790.1,lower,lower+1.08,7,.1,True)
    for s in (790.1,792.3):
        panel(3.96,s,9.4,s,lower,lower+1.08,7,.1,True)
