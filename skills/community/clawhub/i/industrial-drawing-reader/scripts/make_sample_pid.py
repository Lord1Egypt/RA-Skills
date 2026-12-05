#!/usr/bin/env python3
"""生成合成 P&ID DXF 样例（不使用真实图纸）。"""
import os, sys, math

SKILLS_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def _ensure_vendor():
    cad_skill = os.environ.get("CAD_SKILL_DIR", os.path.join(SKILLS_DIR, "cad-file-reader"))
    vp = os.path.join(cad_skill, "vendor")
    if os.path.isdir(vp) and str(vp) not in sys.path:
        sys.path.append(str(vp))
_ensure_vendor()
import ezdxf

def make(path):
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for name, color in [("VALVES",3),("PUMPS",4),("INSTRUMENT",5),("EQUIPMENT",6),
                        ("PIPE",7),("SIGNAL",8),("TEXT",2),("TITLE",1)]:
        doc.layers.add(name, color=color)

    # --- blocks ---
    # gate valve: bowtie (4 lines)
    vb = doc.blocks.new(name="VALVE_GATE")
    vb.add_line((-200,0),(0,100)); vb.add_line((0,100),(200,0))
    vb.add_line((200,0),(0,-100)); vb.add_line((0,-100),(-200,0))
    # centrifugal pump: circle + triangle
    pb = doc.blocks.new(name="PUMP_CENTRIFUGAL")
    pb.add_circle((0,0), 300)
    pb.add_line((-150,-150),(150,-150)); pb.add_line((150,-150),(0,150)); pb.add_line((0,150),(-150,-150))
    # instrument bubble: circle
    ib = doc.blocks.new(name="INSTRUMENT_BUBBLE")
    ib.add_circle((0,0), 150)
    # equipment tank: rect
    tb = doc.blocks.new(name="EQUIPMENT_TANK")
    tb.add_lwpolyline([(-500,-500),(500,-500),(500,500),(-500,500)], close=True)
    # ball valve (Chinese name)
    bb = doc.blocks.new(name="球阀")
    bb.add_circle((0,0), 150)
    bb.add_line((-150,0),(150,0))

    # --- layout ---
    # horizontal pipe at y=0: valve at (1000,0), pump at (3000,0), tank at (6000,0)
    msp.add_line((0,0),(1000,0), dxfattribs={"layer":"PIPE"})
    msp.add_line((1000,0),(3000,0), dxfattribs={"layer":"PIPE"})
    msp.add_line((3000,0),(6000,0), dxfattribs={"layer":"PIPE"})
    # signal line from instrument at (1000,1000) to valve at (1000,0)
    msp.add_line((1000,850),(1000,120), dxfattribs={"layer":"SIGNAL"})
    msp.add_blockref("INSTRUMENT_BUBBLE", (1000,1000), dxfattribs={"layer":"INSTRUMENT"})
    msp.add_blockref("VALVE_GATE", (1000,0), dxfattribs={"layer":"VALVES"})
    msp.add_blockref("PUMP_CENTRIFUGAL", (3000,0), dxfattribs={"layer":"PUMPS"})
    msp.add_blockref("EQUIPMENT_TANK", (6000,0), dxfattribs={"layer":"EQUIPMENT"})
    msp.add_blockref("球阀", (8000,0), dxfattribs={"layer":"VALVES"})
    msp.add_line((6000,0),(8000,0), dxfattribs={"layer":"PIPE"})

    # vertical pipe from pump down and to right
    msp.add_line((3000,0),(3000,-1500), dxfattribs={"layer":"PIPE"})
    msp.add_line((3000,-1500),(6000,-1500), dxfattribs={"layer":"PIPE"})

    # --- texts ---
    msp.add_text("V-101", dxfattribs={"layer":"TEXT","height":80}).set_placement((800,150))
    msp.add_text("P-201", dxfattribs={"layer":"TEXT","height":80}).set_placement((2800,350))
    msp.add_text("TI-301", dxfattribs={"layer":"TEXT","height":80}).set_placement((800,1200))
    msp.add_text("T-401", dxfattribs={"layer":"TEXT","height":80}).set_placement((5800,550))
    msp.add_text("FT-101", dxfattribs={"layer":"TEXT","height":80}).set_placement((2800,-1650))
    msp.add_blockref("INSTRUMENT_BUBBLE", (3000,-1700), dxfattribs={"layer":"INSTRUMENT"})
    msp.add_text("BV-102", dxfattribs={"layer":"TEXT","height":80}).set_placement((7800,150))
    msp.add_text("DN100", dxfattribs={"layer":"TEXT","height":60}).set_placement((1800,50))
    msp.add_text("CHW-1001-100-CS", dxfattribs={"layer":"TEXT","height":60}).set_placement((1800,-400))
    msp.add_text("V-101", dxfattribs={"layer":"TEXT","height":80}).set_placement((1300,-200))
    msp.add_text("1 GB/T 70.1 内六角螺栓 4 8.8 备注", dxfattribs={"layer":"TITLE","height":80}).set_placement((1000,-2200))
    msp.add_text("CHW", dxfattribs={"layer":"TEXT","height":60}).set_placement((3500,50))
    msp.add_text("图号: PID-001", dxfattribs={"layer":"TITLE","height":100}).set_placement((5000,-2500))
    msp.add_text("比例: 1:50", dxfattribs={"layer":"TITLE","height":100}).set_placement((5000,-2650))
    msp.add_text("版本: A", dxfattribs={"layer":"TITLE","height":100}).set_placement((5000,-2800))
    msp.add_text("设计: 化工设计院", dxfattribs={"layer":"TITLE","height":100}).set_placement((5000,-2950))

    doc.saveas(path)
    print("样例已生成: %s" % path)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(__file__),"..","examples","sample_pid.dxf")
    out = os.path.abspath(out)
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)   # 首次运行 examples/ 可能不存在
    make(out)
