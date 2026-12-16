"""
x402Compute: read compute API responses in either naming shape.

The compute API answers with neutral names: plan ids like `sgl-std-1c-1gb`, a pool name in
`provider` (cloud-a, cloud-b, gpu-pool, sandbox), the container-GPU region `gpu-pool`, and fields
`plan`, `region`, `instance_ref`, `base_monthly`. Responses from before 2026-12 used older plan ids
and field names. Both shapes are accepted on input; these helpers send the older plan id and region
(every deploy accepts them) and read either shape.

old shape: remove after sgl-compute public names are live (2026-12)
"""

# [older prefix, neutral prefix]. Both columns are prefix-free, so the swap is exact both ways.
_PLAN_PREFIXES = [
    ("do:", "sgl-cs-"),
    ("runpod-", "sgl-cgpu-"),
    ("vc2-", "sgl-std-"),
    ("vhf-", "sgl-hf-"),
    ("vhp-", "sgl-hp-"),
    ("voc-", "sgl-oc-"),
    ("vcg-", "sgl-gpu-"),
    ("vdc-", "sgl-ded-"),
    ("vbm-", "sgl-metal-"),
]

# Older field name -> neutral field name, for the fields these scripts print.
_OLD_FIELD = {
    "plan": "vultr_plan",
    "region": "vultr_region",
    "instance_ref": "vultr_instance_id",
    "base_monthly": "vultr_monthly",
    "v6_main_ip": "vultr_v6_main_ip",
}
_OLD_POOL = {"vultr": "cloud-a", "digitalocean": "cloud-b", "runpod": "gpu-pool", "agent37": "sandbox"}


def public_plan_id(plan_id):
    """The neutral plan id, whatever shape came in. Show this one."""
    s = str(plan_id or "").strip()
    for old, new in _PLAN_PREFIXES:
        if s.startswith(old):
            return new + s[len(old):]
    return s


def plan_id_input(plan_id):
    """The plan id to SEND: the older form, accepted before and after the rename."""
    s = str(plan_id or "").strip()
    for old, new in _PLAN_PREFIXES:
        if s.startswith(new):
            return old + s[len(new):]
    return s


def region_input(region):
    """The region to SEND: `gpu-pool` goes out as its older id, accepted before and after the rename."""
    s = str(region or "").strip()
    return "runpod" if s == "gpu-pool" else s


def public_region(region):
    s = str(region or "").strip()
    return "gpu-pool" if s == "runpod" else s


def pool_name(provider):
    """The neutral pool name of a `provider` value in either shape."""
    s = str(provider or "").strip()
    return _OLD_POOL.get(s, s)


def field(row, name, default=None):
    """`row[name]`, or the same field under its older name. None and "" count as missing."""
    if not isinstance(row, dict):
        return default
    for key in (name, _OLD_FIELD.get(name), "provider_instance_id" if name == "instance_ref" else None):
        if key and row.get(key) not in (None, ""):
            return row[key]
    return default
