"""Assemble the three Blender variants with their native feature builders."""

import math

import bpy

import blender_shapes as sh

original = dict(sh.palette)
styles=[
    ("Alpine", -3.35, (.93, 1.01, 1.07), 8, (.045,.20,.21),(.026,.095,.11),(.98,.21,.032)),
    ("Transit", 0, (1.05,.88,.92), -5, (.63,.44,.22),(.29,.185,.078),(.12,.26,.24)),
    ("Expedition", 3.35, (.99,1.10,1.04), -14, (.18,.21,.34),(.063,.079,.17),(.75,.90,.075)),
]

def build_part(idx, name):
    model,x,scale,angle,body,shield,accent=styles[idx]
    sh.COLL=model
    for m,color in [("Petrol enamel",body),("Deep petrol",shield),("Signal orange",accent)]:
        sh.palette[m]=(color,*original[m][1:])
    c=sh.collection()
    if name=="shell":
        frame=bpy.data.objects.new(model+" frame",None);c.objects.link(frame)
        frame.empty_display_size=.1;frame.location.x=x;frame.scale=scale;frame.rotation_euler.z=math.radians(angle)
    frame=c.objects.get(model+" frame")
    previous=set(c.objects)

    sh.builders[name]()
    if name=="pocket" and idx==1:
        for n in range(3):
            sh.block("Transit reflective slat "+str(n),0,-1.066,-.89-n*.09,.64,.06,.024,"Anodized metal",.009)
    if name=="locks" and idx==2:
        for sign in (-1,1):
            sh.pipe("Expedition tool loop "+str(sign),[(sign*1.23,-.10,.50),(sign*1.50,-.07,.39),(sign*1.55,-.08,.04),(sign*1.28,-.11,-.04)],.055,"Signal orange")
    for o in set(c.objects)-previous:o.parent=frame
