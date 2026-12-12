"""Native meshes, curves, materials and modifiers for the Blender design."""

import math

import bpy

COLL = "Fieldpack"
palette = {
    "Petrol enamel": ((0.048, 0.195, 0.21), .49, .32),
    "Deep petrol": ((0.023, .088, .10), .35, .40),
    "Ballistic nylon": ((.024, .038, .041), .02, .76),
    "Graphite": ((.036, .053, .055), .52, .38),
    "Anodized metal": ((.25, .31, .29), .84, .28),
    "Signal orange": ((.98, .22, .039), .29, .35),
    "Seam": ((.25, .29, .24), .04, .70),
}

def material(n):
    material_name = COLL + " | " + n
    m = bpy.data.materials.get(material_name)
    if not m:
        rgb, metal, rough = palette[n]
        m = bpy.data.materials.new(material_name)
        m.diffuse_color = (*rgb, 1)
        m.use_nodes = True
        p = m.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value = (*rgb, 1)
        p.inputs["Metallic"].default_value = metal
        p.inputs["Roughness"].default_value = rough
        m.metallic = metal
        m.roughness = rough
    return m

def collection():
    c = bpy.data.collections.get(COLL)
    if c is None:
        c = bpy.data.collections.new(COLL)
        bpy.context.scene.collection.children.link(c)
    return c

def mesh(name, v, f, mat, radius=0, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(v, [], f)
    data.update()
    obj = bpy.data.objects.new(name, data)
    collection().objects.link(obj)
    obj.data.materials.append(material(mat))
    for p in data.polygons:
        p.use_smooth = smooth
    if radius:
        b = obj.modifiers.new("Machined edge", "BEVEL")
        b.width, b.segments = radius, 3
        b.harden_normals = True
        obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return obj

def loft(name, outline, layers, mat, radius=0, smooth=False):
    # Outline winds counter-clockwise as seen from the front. Layers run back to front.
    n = len(outline)
    verts = [(x*s, y, z*s+h) for y,s,h in layers for x,z in outline]
    faces = [tuple(range(n-1,-1,-1))]
    for k in range(len(layers)-1):
        for i in range(n):
            j=(i+1)%n
            faces.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
    faces.append(tuple(range((len(layers)-1)*n,len(layers)*n)))
    return mesh(name,verts,faces,mat,radius,smooth)

def block(n,x,y,z,w,d,h,mat,r=.03,roll=0):
    a,b,c=w/2,d/2,h/2
    v=[(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),(-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)]
    f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=mesh(n,v,f,mat,r)
    o.location=(x,y,z)
    o.rotation_euler.y=roll
    return o

def pipe(n,points,r,mat,closed=False):
    d=bpy.data.curves.new(n,"CURVE")
    d.dimensions="3D"
    d.bevel_depth=r
    d.bevel_resolution=3
    d.resolution_u=12
    s=d.splines.new("BEZIER")
    s.bezier_points.add(len(points)-1)
    for bp,p in zip(s.bezier_points,points):
        bp.co=p
        bp.handle_left_type=bp.handle_right_type="AUTO"
    s.use_cyclic_u=closed
    o=bpy.data.objects.new(n,d)
    collection().objects.link(o)
    d.materials.append(material(mat))
    return o

def outline():
    pts=[]
    for i in range(48):
        t=2*math.pi*i/48
        a,b=math.cos(t),math.sin(t)
        z=1.92*math.copysign(abs(b)**.62,b)
        x=(1.27+.055*z)*math.copysign(abs(a)**.62,a)
        pts.append((x,z))
    return pts

def shell():
    p=outline()
    loft("Tub | rear impact cushion",p,[(.67,.82,0),(.55,.96,0),(.29,1.01,0),(.08,1,0)],"Ballistic nylon",.042,True)
    loft("Tub | compression gasket",p,[(.12,1.01,0),(-.06,1.017,0),(-.12,1.005,0)],"Graphite",.023,True)
    loft("Tub | petrol composite",p,[(-.08,1,0),(-.28,1,0),(-.55,.94,.02),(-.69,.80,.06)],"Petrol enamel",.038,True)

def armor():
    p=[(-1.08,.09),(-.78,-.17),(.0,-.33),(.78,-.17),(1.08,.09),(1.10,1.03),(.8,1.52),(.45,1.66),(-.45,1.66),(-.8,1.52),(-1.10,1.03)]
    loft("Shield | perimeter reveal",p,[(-.55,1.02,0),(-.73,1.005,0)],"Graphite",.035)
    loft("Shield | stamped crown",p,[(-.70,1,0),(-.78,.945,.045),(-.83,.82,.13)],"Deep petrol",.038)
    for s in [-1,1]:
        p=[(.74,.00),(1.02,.20),(1.09,.91),(.93,.76)]
        p=[(s*x,z) for x,z in (p if s==1 else list(reversed(p)))]
        loft("Shoulder fairing "+str(s),p,[(-.71,1,0),(-.81,1,0)],"Petrol enamel",.024)

def pocket():
    p=[(-.94,-1.42),(-.65,-1.64),(.65,-1.64),(.94,-1.42),(1.02,-.58),(.8,-.35),(.0,-.46),(-.80,-.35),(-1.02,-.58)]
    loft("Pod | hinge gasket",p,[(-.52,1.04,0),(-.81,1,0)],"Graphite",.05)
    loft("Pod | protective cover",p,[(-.75,1,0),(-.91,.97,-.02),(-1.04,.82,-.12)],"Petrol enamel",.055)
    block("Pod | slide latch",0,-1.06,-.53,.38,.10,.13,"Graphite",.034)
    block("Pod | latch thumb",0,-1.124,-.52,.18,.035,.077,"Signal orange",.012)
    for j in range(3):
        for s in [-1,1]:
            block(f"Pod tread {s} {j}",s*(.31+.11*j),-1.052,-1.26,.054,.052,.29,"Deep petrol",.018,s*.17)

def fins():
    for j in range(4):
        for s in [-1,1]:
            z=.20+j*.19
            pipe(f"Crown rib {s} {j}",[(s*.12,-.848,z),(s*.44,-.851,z+.10),(s*.72,-.833,z+.24)],.032,"Petrol enamel")
    block("Serial badge",.0,-.854,1.32,.46,.04,.12,"Anodized metal",.022)
    for j in range(3):
        block(f"Serial cut {j}",-.115+.078*j,-.879,1.32,.03,.018,.055,"Graphite",.005)

def band(name,path,width,thick,mat):
    verts=[]
    for x,y,z in path:
        verts.extend([(x-width/2,y-thick/2,z),(x+width/2,y-thick/2,z),(x+width/2,y+thick/2,z),(x-width/2,y+thick/2,z)])
    faces = [(0, 1, 2, 3)]
    # The suspension path descends in Z. Reverse the side and cap winding so
    # the closed strap faces outward.
    for k in range(len(path) - 1):
        for i in range(4):
            j = (i + 1) % 4
            faces.append((k * 4 + i, (k + 1) * 4 + i, (k + 1) * 4 + j, k * 4 + j))
    last = len(verts) - 4
    faces.append(tuple(range(last + 3, last - 1, -1)))
    return mesh(name, verts, faces, mat, .043, True)

def harness():
    for s in [-1,1]:
        path=[(s*.63,.49,1.51),(s*.68,.83,1.45),(s*.81,1.20,1.05),(s*.83,1.35,.59),(s*.72,1.34,.03),(s*.55,1.18,-.68),(s*.59,.90,-1.18),(s*.83,.39,-1.53)]
        band(f"Suspension strap {s}",path,.33,.12,"Ballistic nylon")
        for edge in [-1,1]:
            pipe(f"Strap binding {s} {edge}",[(x+edge*.128,y+.062,z) for x,y,z in path],.012,"Seam")
        block(f"Rear ventilation pad {s}",s*.39,.66,-.14,.57,.22,2.22,"Graphite",.095)
        block(f"Adjuster {s}",s*.60,1.17,-.72,.37,.14,.22,"Anodized metal",.04)

def handle():
    arch=[(-.58,.12,1.67),(-.54,.16,2.12),(-.33,.16,2.29),(.33,.16,2.29),(.54,.16,2.12),(.58,.12,1.67)]
    pipe("Carry bow",arch,.102,"Graphite")
    block("Carry grip",0,.16,2.26,.78,.27,.20,"Signal orange",.079)
    for j in range(5):
        block(f"Grip ridge {j}",(j-2)*.112,.16,2.274,.027,.274,.195,"Graphite",.012)
    for s in [-1,1]:
        block(f"Handle foot {s}",s*.58,.12,1.78,.29,.33,.25,"Graphite",.04)

def locks():
    for s in [-1,1]:
        x=s*1.17
        for j,z in enumerate([-.86,.60]):
            block(f"Anchor {s} {j}",x,-.43,z,.22,.30,.44,"Graphite",.048,s*.10)
            block(f"Lock {s} {j}",x,-.61,z,.17,.10,.21,"Anodized metal",.028,s*.10)
            block(f"Release {s} {j}",x,-.673,z,.10,.035,.13,"Signal orange",.012,s*.10)
    block("Lower bumper",0,-.25,-1.88,1.22,.54,.12,"Graphite",.046)

def zipper():
    p=outline()
    for y,mat in [(.09,"Anodized metal"),(.022,"Deep petrol")]:
        pipe("Perimeter rail "+mat,[(x*1.012,y,z*1.012) for x,z in p],.024,mat,True)
    for s in [-1,1]:
        for j in range(2):
            z=1.0+j*.24
            x=s*(1.18-.10*j)
            block(f"Zip carriage {s} {j}",x,.035,z,.16,.27,.20,"Anodized metal",.032,s*-.26)
            pipe(f"Pull cord {s} {j}",[(x,.03,z),(x+s*.17,-.10,z-.16),(x+s*.20,-.15,z-.36)],.032,"Signal orange")
            block(f"Pull tip {s} {j}",x+s*.20,-.15,z-.37,.07,.084,.14,"Graphite",.022,s*.21)

builders=dict(shell=shell,armor=armor,pocket=pocket,fins=fins,harness=harness,handle=handle,locks=locks,zip=zipper)
