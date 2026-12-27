"""Small repeatable elements in campus metres, dimensions estimated from views."""
import math
import bmesh
from mathutils import Matrix


def tube(bm, a, b, radius, material):
    d = b-a
    if d.length < .001:
        return
    transform = Matrix.Translation((a+b)/2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    result = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=radius,
                                   radius2=radius, depth=d.length, matrix=transform)
    for vertex in result["verts"]:
        for face in vertex.link_faces:
            face.material_index = material


def flag(bm, base, tip, right, axis, up, colors, size, emblem=None):
    tube(bm, base, tip, .035, 5)
    pole = (tip-base).normalized()
    def point(u,v):
        return tip + size*(right*u*1.5 - pole*(v+.04+.16*u*u)
                          + axis*(.09*math.sin(9*u)*u))
    def patch(points, mat, lift=.003):
        for sign in (-1,1):
            verts = [bm.verts.new(p+axis*(sign*lift)) for p in points[::sign]]
            bm.faces.new(verts).material_index = mat
    for i in range(18):
        x,y = i/18,(i+1)/18
        patch([point(x,0),point(y,0),point(y,1),point(x,1)], colors[i*len(colors)//18])
    if emblem == 'eu':
        for k in range(12):
            a = k*math.tau/12
            x,y = .50+.209*math.sin(a),.5+.314*math.cos(a)
            star = [point(x+r*.667*math.sin(t),y-r*math.cos(t)) for j in range(10)
                    for t,r in [(j*math.pi/5,.047 if j%2==0 else .02)]]
            patch(star,16,.014)
    elif emblem == 'campus':
        for i in range(6):
            patch([point(.27,.72),point(.29+i*.083,.22+i*.035),
                   point(.35+i*.083,.24+i*.035)],18,.022)
