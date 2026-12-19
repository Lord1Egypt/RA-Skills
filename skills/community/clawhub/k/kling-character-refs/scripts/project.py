"""A local look check, individual reference pages and optional motion tests."""
from hashlib import sha256
from auth import require
from safety import picture, dimensions

PAGES = {
    "look":"Single full-length casting portrait. Neutral pose, clear silhouette, plain backdrop.",
    "turnaround":"Use @anchor. One consistent full-body figure shown front, exact profile and rear, left to right. Align eyes and ground lines. Keep shoes visible and preserve asymmetry.",
    "face":"Use @anchor. Two matching close views, frontal and profile, at equal scale.",
    "expressions":"Use @anchor. A two by two grid. Fixed lens, wardrobe and light. Change only facial performance.",
    "wardrobe":"Preserve the face and build of @anchor. Change only the specified styling.",
    "view":"Preserve the identity and costume of @anchor. Render only the requested angle.",
    "trial":"Start with @start. Keep proportions and identity stable throughout the performance."
}


def options(sub):
    sub.add_parser("review",allow_abbrev=False).add_argument("image")


def review(args):
    data = picture(args.image)
    return dict(size=dimensions(data),revision=sha256(data).hexdigest(),generation_tasks=0)


def prepare(spec):
    page = spec.get("page")
    require(page in PAGES and isinstance(spec.get("prompt"),str) and spec["prompt"].strip(),
            "Choose a page and describe the character or performance.")
    video = page=="trial"
    allowed = {"page","prompt","model"}
    if page!="look":
        allowed.update(("anchor","approved"))
    allowed.update(("duration","resolution","last") if video else ("aspect_ratio","refs"))
    require(set(spec)<=allowed,"Unexpected character option.")
    refs = []
    revision = None
    if page!="look":
        data = picture(spec.get("anchor"))
        revision = sha256(data).hexdigest()
        require(spec.get("approved")==revision,"Review the current look with the user before continuing.")
        refs.append(("first_frame","start",data) if video else ("refer_image","anchor",data))
    prompt = PAGES[page]+"\n"+spec["prompt"]
    if video:
        if "last" in spec:
            refs.append(("last_frame","end",picture(spec["last"])))
            prompt += "\nFinish on @end."
    else:
        if page in ("look","wardrobe","view"):
            spec.setdefault("aspect_ratio","2:3")
        extra = spec.get("refs",[])
        require(isinstance(extra,list) and len(extra)+len(refs)<=10,"Check image references.")
        for i,path in enumerate(extra,1):
            require(("@r"+str(i)) in spec["prompt"], "Explain each @r1, @r2 reference.")
            refs.append(("refer_image","r"+str(i),picture(path)))
    return ("video" if video else "image"),prompt,refs,revision
