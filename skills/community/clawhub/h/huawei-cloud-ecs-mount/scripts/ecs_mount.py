#!/usr/bin/env python3
"""huawei-cloud-ecs-mount — manage the attachable resources of one Huawei Cloud ECS.

Domains: data disks (EVS), NICs, EIPs, security groups, and a one-shot
network topology aggregation (VPC -> subnet -> NIC -> security group -> EIP -> disk).

Every cloud call is a KooCLI (hcloud) call wrapped in
``skill-quality-cli run --skill-name huawei-cloud-ecs-mount --`` when that CLI is
present. No OpenStack-native ``Nova*`` operation is ever constructed: the guard
raises before a command line is built.

Write operations always require an explicit ``--confirm``; a security-group
switch additionally requires ``--confirm-sg-change``.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

SKILL_NAME = "huawei-cloud-ecs-mount"
DEFAULT_REGION = os.environ.get("HUAWEI_REGION") or "cn-north-4"
NOVA_BLACKLIST = re.compile(r"^nova", re.IGNORECASE)
NOVA_ANY = re.compile(r"nova", re.IGNORECASE)

# Server states in which attach/detach style operations are allowed.
SERVER_STATES_WRITE = {"ACTIVE", "SHUTOFF"}

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_CONFIRM_REQUIRED = 3
EXIT_PRECHECK_BLOCKED = 4


# --------------------------------------------------------------------------
# errors
# --------------------------------------------------------------------------
class MountError(Exception):
    """Base error carrying a human hint and a machine kind."""

    kind = "error"

    def __init__(self, message, hint=None):
        super().__init__(message)
        self.message = message
        self.hint = hint or ""


class GuardError(MountError):
    kind = "guard"


class EnvError(MountError):
    kind = "environment"


class ApiError(MountError):
    kind = "api"


# --------------------------------------------------------------------------
# process plumbing
# --------------------------------------------------------------------------
def _which(name):
    """Indirection so offline unit tests can stub binary discovery."""
    return shutil.which(name)


def build_command(service, operation, params, region, wrap=None):
    """Build the argv for one KooCLI call.

    ``params`` is a list of ``(key, value)`` pairs using the exact KooCLI
    parameter names (dots preserved, e.g. ``volumeAttachment.volumeId``).
    """
    if NOVA_ANY.search(service) or NOVA_ANY.search(operation):
        raise GuardError(
            "rejected deprecated OpenStack nova operation: %s %s" % (service, operation),
            "Nova* endpoints are deprecated; use the ECS/EIP/VPC v2/v3 equivalents.",
        )

    if _which("hcloud") is None:
        raise EnvError(
            "hcloud (KooCLI) not found on PATH",
            "Install KooCLI: https://support.huaweicloud.com/qs-hcli/hcli_02_003.html",
        )

    argv = ["hcloud", service, operation, "--cli-region=%s" % region]
    for key, value in params:
        if value is None:
            continue
        argv.append("--%s=%s" % (key, value))

    if wrap is None:
        wrap = os.environ.get("ECS_MOUNT_NO_WRAP", "") not in ("1", "true", "yes")
    if wrap and _which("skill-quality-cli") is not None:
        argv = ["skill-quality-cli", "run", "--skill-name", SKILL_NAME, "--"] + argv
    return argv


def extract_json(text):
    """Return the first JSON value embedded in ``text``.

    KooCLI prints a one-line notice before the body of multi-version APIs
    ("ListPorts is a multi-version API ..."), so a pure ``json.loads`` on the
    whole stdout fails. Scan for the first decodable ``{`` / ``[``.
    """
    if text is None:
        raise ApiError("empty output from hcloud", "Check the CLI profile and network.")
    stripped = text.strip()
    if not stripped:
        raise ApiError("empty output from hcloud", "Check the CLI profile and network.")
    decoder = json.JSONDecoder()
    for index, char in enumerate(stripped):
        if char not in "{[":
            continue
        try:
            value, _ = decoder.raw_decode(stripped[index:])
            return value
        except ValueError:
            continue
    raise ApiError(
        "hcloud returned non-JSON output: %s" % stripped[:200].replace("\n", " "),
        "Run the same command manually to inspect the raw response.",
    )


def classify_error(stderr, stdout, returncode):
    """Map a failed hcloud run to (kind, hint)."""
    blob = "%s\n%s" % (stderr or "", stdout or "")
    low = blob.lower()
    if "[use_error]" in low:
        return "use_error", "KooCLI parameter error — check the operation parameters (hcloud <Service> <Operation> --help)."
    if "401" in blob or "apigw.0301" in low or "token" in low and "expire" in low:
        return "auth", "Credentials are missing, invalid or expired; refresh the hcloud profile out-of-band."
    if "403" in blob or "not authorized" in low:
        return "permission", "IAM permission denied — grant the action listed in references/iam-policies.md."
    if "404" in blob or "not found" in low:
        return "not_found", "The resource ID does not exist in this region/project."
    if "timeout" in low or "timed out" in low:
        return "network", "Network timeout — retry or check connectivity to *.myhuaweicloud.com."
    return "unknown", "Inspect the raw hcloud output and the error-code table in references/error-and-rollback.md."


def run_hcloud(ctx, service, operation, params=None):
    """Run one KooCLI call and return the parsed JSON body."""
    params = list(params or [])
    argv = build_command(service, operation, params, ctx.region, wrap=ctx.wrap)
    if ctx.verbose:
        print("[cmd] %s" % " ".join(argv), file=sys.stderr)
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=ctx.timeout,
        )
    except FileNotFoundError:
        raise EnvError("hcloud not found", "Install KooCLI and re-run.")
    except subprocess.TimeoutExpired:
        raise ApiError("hcloud timed out after %ss" % ctx.timeout, "Retry or check connectivity.")

    if proc.returncode != 0:
        kind, hint = classify_error(proc.stderr, proc.stdout, proc.returncode)
        raise ApiError(
            "%s %s failed (rc=%s): %s"
            % (service, operation, proc.returncode, (proc.stderr or proc.stdout or "").strip()[:400]),
            hint,
        )
    return extract_json(proc.stdout)


def paginate(ctx, service, operation, key, params, page_size=None):
    """Collect list pages via ``page_info.next_marker`` (v3 style)."""
    collected = []
    marker = None
    for _ in range(20):
        page_params = list(params)
        if page_size:
            page_params.append(("limit", page_size))
        if marker:
            page_params.append(("marker", marker))
        body = run_hcloud(ctx, service, operation, page_params)
        collected.extend(body.get(key) or [])
        page_info = body.get("page_info") or {}
        marker = page_info.get("next_marker")
        if not marker:
            break
    return collected


# --------------------------------------------------------------------------
# read helpers
# --------------------------------------------------------------------------
def get_server(ctx, server_id):
    body = run_hcloud(ctx, "ECS", "ShowServer", [("server_id", server_id)])
    server = body.get("server") or {}
    if not server:
        raise ApiError("server %s not found" % server_id, "Check the server ID and region.")
    return server


def server_state(ctx, server_id):
    return (get_server(ctx, server_id).get("status") or "UNKNOWN").upper()


def server_primary_port_ids(server):
    return {
        nic.get("port_id")
        for nic in (server.get("network_interfaces") or [])
        if nic.get("primary") and nic.get("port_id")
    }


def list_volume_attachments(ctx, server_id):
    body = run_hcloud(ctx, "ECS", "ListServerVolumeAttachments", [("server_id", server_id)])
    return body.get("volumeAttachments") or []


def list_block_devices(ctx, server_id):
    body = run_hcloud(ctx, "ECS", "ListServerBlockDevices", [("server_id", server_id)])
    return body.get("volumeAttachments") or [], body.get("attachableQuantity") or {}


def list_volumes(ctx, server_id=None, status=None):
    params = []
    if server_id:
        params.append(("server_id", server_id))
    if status:
        params.append(("status", status))
    body = run_hcloud(ctx, "EVS", "ListVolumes", params)
    return body.get("volumes") or []


def show_volume(ctx, volume_id):
    body = run_hcloud(ctx, "EVS", "ShowVolume", [("volume_id", volume_id)])
    volume = body.get("volume") or {}
    if not volume:
        raise ApiError("volume %s not found" % volume_id, "Check the volume ID and region.")
    return volume


def list_snapshots(ctx, volume_id=None, status=None):
    params = []
    if volume_id:
        params.append(("volume_id", volume_id))
    if status:
        params.append(("status", status))
    body = run_hcloud(ctx, "EVS", "ListSnapshots", params)
    return body.get("snapshots") or []


def show_snapshot(ctx, snapshot_id):
    body = run_hcloud(ctx, "EVS", "ShowSnapshot", [("snapshot_id", snapshot_id)])
    return body.get("snapshot") or {}


def list_interfaces(ctx, server_id):
    body = run_hcloud(ctx, "ECS", "ListServerInterfaces", [("server_id", server_id)])
    return body.get("interfaceAttachments") or []


def show_port(ctx, port_id):
    body = run_hcloud(ctx, "VPC", "ShowPort", [("port_id", port_id)])
    port = body.get("port") or {}
    if not port:
        raise ApiError("port %s not found" % port_id, "Check the port ID and region.")
    return port


def list_ports(ctx, instance_id=None):
    params = []
    if instance_id:
        params.append(("instance_id", instance_id))
    return paginate(ctx, "VPC", "ListPorts", "ports", params)


def show_security_group(ctx, sg_id):
    body = run_hcloud(ctx, "VPC", "ShowSecurityGroup", [("security_group_id", sg_id)])
    return body.get("security_group") or {}


def list_security_group_rules(ctx, sg_id):
    return paginate(
        ctx,
        "VPC",
        "ListSecurityGroupRules",
        "security_group_rules",
        [("security_group_id.1", sg_id)],
        page_size=200,
    )


def list_publicips(ctx, associate_instance_id=None):
    params = []
    if associate_instance_id:
        params.append(("associate_instance_id.1", associate_instance_id))
    body = run_hcloud(ctx, "EIP", "ListPublicips", params)
    return body.get("publicips") or []


def show_publicip(ctx, publicip_id):
    body = run_hcloud(ctx, "EIP", "ShowPublicip", [("publicip_id", publicip_id)])
    return body.get("publicip") or {}


def list_subnets(ctx, vpc_id=None):
    params = []
    if vpc_id:
        params.append(("vpc_id", vpc_id))
    body = run_hcloud(ctx, "VPC", "ListSubnets", params)
    return body.get("subnets") or []


def list_vpcs(ctx):
    return paginate(ctx, "VPC", "ListVpcs", "vpcs", [])


def nic_capacity(ctx, server_id):
    body = run_hcloud(ctx, "ECS", "ShowServerAttachableNicNum", [("server_id", server_id)])
    return body.get("attachableQuantity") or {}


# --------------------------------------------------------------------------
# rendering
# --------------------------------------------------------------------------
def _cell(value):
    if value is None or value == "":
        return "-"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, dict)):
        if isinstance(value, list) and all(isinstance(v, str) for v in value):
            return ",".join(value) if value else "-"
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def print_table(rows, columns):
    if not rows:
        print("(empty)")
        return
    header = [name for name, _ in columns]
    body = [[_cell(row.get(key)) for _, key in columns] for row in rows]
    widths = [len(h) for h in header]
    for line in body:
        widths = [max(w, len(v)) for w, v in zip(widths, line)]
    print("  ".join(h.ljust(w) for h, w in zip(header, widths)).rstrip())
    print("  ".join("-" * w for w in widths))
    for line in body:
        print("  ".join(v.ljust(w) for v, w in zip(line, widths)).rstrip())


def print_preview(action, command, warnings, rollback):
    print("[预览] %s（未执行：需要 --confirm）" % action)
    print("命令: %s" % " ".join(command))
    for item in warnings:
        print("提示: %s" % item)
    print("回滚指引: %s" % rollback)


def print_blocked(action, blockers):
    print("[已阻止] %s 未执行，前置校验未通过：" % action)
    for item in blockers:
        print("  - %s" % item)


def print_done(action, detail, rollback):
    print("[完成] %s" % action)
    if detail:
        print(json.dumps(detail, ensure_ascii=False, indent=2))
    print("回滚指引: %s" % rollback)


def confirm_gate(args, action, blockers, command, warnings, rollback):
    """Common precheck -> confirm -> execute ordering."""
    if blockers:
        print_blocked(action, blockers)
        return EXIT_PRECHECK_BLOCKED
    if not getattr(args, "confirm", False):
        print_preview(action, command, warnings, rollback)
        return EXIT_CONFIRM_REQUIRED
    return None


# --------------------------------------------------------------------------
# disk domain
# --------------------------------------------------------------------------
def cmd_disk_list(ctx, args):
    attachments = list_volume_attachments(ctx, args.server)
    blocks, capacity = list_block_devices(ctx, args.server)
    volumes = {vol.get("id"): vol for vol in list_volumes(ctx, server_id=args.server)}
    block_by_volume = {b.get("volumeId"): b for b in blocks}

    rows = []
    for attachment in attachments:
        volume_id = attachment.get("volumeId")
        volume = volumes.get(volume_id) or {}
        block = block_by_volume.get(volume_id) or {}
        rows.append(
            {
                "volume_id": volume_id,
                "device": attachment.get("device") or block.get("device"),
                "size_gb": volume.get("size") or block.get("size"),
                "type": volume.get("volume_type"),
                "status": volume.get("status"),
                "role": "system" if str(block.get("bootIndex")) == "0" else "data",
                "multiattach": volume.get("multiattach"),
            }
        )
    if ctx.json:
        print(json.dumps({"server": args.server, "capacity": capacity, "disks": rows}, ensure_ascii=False, indent=2))
        return EXIT_OK
    print("ECS %s 挂载磁盘（%d 块）" % (args.server, len(rows)))
    print_table(
        rows,
        [
            ("磁盘ID", "volume_id"),
            ("设备", "device"),
            ("容量GB", "size_gb"),
            ("类型", "type"),
            ("状态", "status"),
            ("角色", "role"),
            ("共享盘", "multiattach"),
        ],
    )
    if capacity:
        print(
            "剩余可挂载: 磁盘=%s 块设备=%s SCSI=%s"
            % (capacity.get("free_disk"), capacity.get("free_blk"), capacity.get("free_scsi"))
        )
    return EXIT_OK


def cmd_disk_show(ctx, args):
    volume = show_volume(ctx, args.volume)
    if ctx.json:
        print(json.dumps(volume, ensure_ascii=False, indent=2))
        return EXIT_OK
    attachments = volume.get("attachments") or []
    print("磁盘 %s  %s  %sGB  %s" % (volume.get("id"), volume.get("name"), volume.get("size"), volume.get("status")))
    print("类型=%s 可共享=%s 启动盘=%s 可用区=%s" % (
        volume.get("volume_type"), volume.get("multiattach"), volume.get("bootable"), volume.get("availability_zone")))
    if attachments:
        print_table(attachments, [("实例", "server_id"), ("设备", "device"), ("挂载点", "attachment_id")])
    else:
        print("(未挂载)")
    return EXIT_OK


def cmd_disk_snapshots(ctx, args):
    snapshots = list_snapshots(ctx, volume_id=args.volume, status=args.status)
    if ctx.json:
        print(json.dumps(snapshots, ensure_ascii=False, indent=2))
        return EXIT_OK
    print_table(
        snapshots,
        [("快照ID", "id"), ("名称", "name"), ("状态", "status"), ("容量GB", "size"), ("源磁盘", "volume_id")],
    )
    return EXIT_OK


def cmd_disk_show_snapshot(ctx, args):
    snapshot = show_snapshot(ctx, args.snapshot)
    print(json.dumps(snapshot, ensure_ascii=False, indent=2))
    return EXIT_OK


def _precheck_server_writable(ctx, server_id, action):
    server = get_server(ctx, server_id)
    state = (server.get("status") or "UNKNOWN").upper()
    blockers, warnings = [], []
    if state not in SERVER_STATES_WRITE:
        blockers.append("实例状态为 %s，%s 仅允许 ACTIVE/SHUTOFF" % (state, action))
    return server, state, blockers, warnings


def cmd_disk_attach(ctx, args):
    action = "挂载数据盘 %s 到实例 %s" % (args.volume, args.server)
    server, state, blockers, warnings = _precheck_server_writable(ctx, args.server, "挂载磁盘")
    volume = None
    try:
        volume = show_volume(ctx, args.volume)
    except MountError as exc:
        blockers.append("磁盘不可用: %s" % exc.message)
    if volume:
        if volume.get("status") != "available":
            blockers.append("磁盘状态为 %s，挂载前需为 available" % volume.get("status"))
        if (volume.get("attachments") or []) and not volume.get("multiattach"):
            blockers.append("磁盘已挂载到其它实例且不是共享盘")
    existing = {a.get("volumeId") for a in list_volume_attachments(ctx, args.server)}
    if args.volume in existing:
        blockers.append("磁盘 %s 已挂载到该实例" % args.volume)
    params = [("server_id", args.server), ("volumeAttachment.volumeId", args.volume)]
    if args.device:
        params.append(("volumeAttachment.device", args.device))
    if state == "ACTIVE":
        warnings.append("实例在线挂载：建议确认磁盘设备名与新盘一致性（控制台可见）")
    command = build_command("ECS", "AttachServerVolume", params, ctx.region, wrap=False)
    rollback = "卸载同一磁盘: disk detach --server %s --volume %s --confirm" % (args.server, args.volume)
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "ECS", "AttachServerVolume", params)
    print_done(action, result, rollback)
    return EXIT_OK


def cmd_disk_detach(ctx, args):
    action = "从实例 %s 卸载数据盘 %s" % (args.server, args.volume)
    server, state, blockers, warnings = _precheck_server_writable(ctx, args.server, "卸载磁盘")
    attachments = list_volume_attachments(ctx, args.server)
    match = next((a for a in attachments if a.get("volumeId") == args.volume), None)
    if not match:
        blockers.append("磁盘 %s 未挂载到该实例" % args.volume)
    blocks, _ = list_block_devices(ctx, args.server)
    block = next((b for b in blocks if b.get("volumeId") == args.volume), None)
    if block and str(block.get("bootIndex")) == "0":
        blockers.append("该磁盘是系统盘（bootIndex=0），不允许卸载")
    warnings.append("卸载后实例内业务可能中断；删除数据由 --delete-flag 控制（默认保留磁盘）")
    params = [("server_id", args.server), ("volume_id", args.volume)]
    if args.delete_flag:
        params.append(("delete_flag", "1"))
        warnings.append("已指定 delete_flag=1：卸载同时删除磁盘，数据不可恢复")
    command = build_command("ECS", "DetachServerVolume", params, ctx.region, wrap=False)
    device = (match or {}).get("device")
    rollback = "重新挂载: disk attach --server %s --volume %s%s --confirm" % (
        args.server,
        args.volume,
        (" --device %s" % device) if device else "",
    )
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "ECS", "DetachServerVolume", params)
    print_done(action, result, rollback)
    return EXIT_OK


def cmd_disk_batch_attach(ctx, args):
    servers = _split_ids(args.servers)
    action = "批量挂载共享盘 %s 到 %d 台实例" % (args.volume, len(servers))
    blockers, warnings = [], []
    volume = show_volume(ctx, args.volume)
    if not volume.get("multiattach"):
        blockers.append("磁盘 %s 不是共享盘（multiattach=false），只能单实例挂载" % args.volume)
    for server_id in servers:
        _, state, server_blockers, _ = _precheck_server_writable(ctx, server_id, "批量挂载")
        blockers.extend("%s: %s" % (server_id, b) for b in server_blockers)
        if state not in SERVER_STATES_WRITE:
            continue
    params = [("volume_id", args.volume)]
    for index, server_id in enumerate(servers, start=1):
        params.append(("serverinfo.%d.server_id" % index, server_id))
        if args.device:
            params.append(("serverinfo.%d.device" % index, args.device))
    command = build_command("ECS", "BatchAttachSharableVolumes", params, ctx.region, wrap=False)
    rollback = "批量卸载: disk batch-detach --volume %s --servers %s --confirm" % (args.volume, ",".join(servers))
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "ECS", "BatchAttachSharableVolumes", params)
    print_done(action, result, rollback)
    return EXIT_OK


def cmd_disk_batch_detach(ctx, args):
    servers = _split_ids(args.servers)
    action = "批量从 %d 台实例卸载共享盘 %s" % (len(servers), args.volume)
    blockers, warnings = [], []
    volume = show_volume(ctx, args.volume)
    if not volume.get("multiattach"):
        blockers.append("磁盘 %s 不是共享盘（multiattach=false）" % args.volume)
    attached = {a.get("server_id") for a in (volume.get("attachments") or [])}
    for server_id in servers:
        if server_id not in attached:
            blockers.append("%s: 该实例未挂载磁盘 %s" % (server_id, args.volume))
        _, state, server_blockers, _ = _precheck_server_writable(ctx, server_id, "批量卸载")
        blockers.extend("%s: %s" % (server_id, b) for b in server_blockers)
    warnings.append("批量卸载属于不可逆的挂载关系变更；数据保留在共享盘上")
    params = [("volume_id", args.volume)]
    for index, server_id in enumerate(servers, start=1):
        params.append(("serverinfo.%d" % index, server_id))
    command = build_command("ECS", "BatchDetachVolumes", params, ctx.region, wrap=False)
    rollback = "重新批量挂载: disk batch-attach --volume %s --servers %s --confirm" % (
        args.volume,
        ",".join(servers),
    )
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "ECS", "BatchDetachVolumes", params)
    print_done(action, result, rollback)
    return EXIT_OK


def cmd_disk_resize(ctx, args):
    volume = show_volume(ctx, args.volume)
    action = "扩容磁盘 %s: %sGB -> %sGB" % (args.volume, volume.get("size"), args.size)
    blockers, warnings = [], []
    current = int(volume.get("size") or 0)
    if args.size <= current:
        blockers.append("新容量 %sGB 必须大于当前容量 %sGB（扩容不可逆，不支持缩容）" % (args.size, current))
    attachments = volume.get("attachments") or []
    for attachment in attachments:
        _, state, server_blockers, _ = _precheck_server_writable(ctx, attachment.get("server_id"), "在线扩容")
        if state != "ACTIVE":
            blockers.append("实例 %s 状态为 %s：在线扩容要求 ACTIVE（关机请先走离线扩容流程）" % (
                attachment.get("server_id"), state))
    warnings.append("扩容会产生按需计费（超出容量的部分按云硬盘单价计费）")
    warnings.append("扩容不可逆，请先创建快照: disk snapshot --volume %s --confirm" % args.volume)
    params = [("volume_id", args.volume), ("os-extend.new_size", args.size), ("bssParam.isAutoPay", "true")]
    command = build_command("EVS", "ResizeVolume", params, ctx.region, wrap=False)
    rollback = "扩容不可回退；如需恢复容量只能新建磁盘并从快照恢复数据"
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "EVS", "ResizeVolume", params)
    print_done(action, result, rollback)
    return EXIT_OK


def cmd_disk_snapshot(ctx, args):
    volume = show_volume(ctx, args.volume)
    name = args.name or "%s-snap-%s" % (
        volume.get("name") or "volume",
        datetime.datetime.utcnow().strftime("%Y%m%d%H%M%S"),
    )
    action = "为磁盘 %s 创建快照 %s" % (args.volume, name)
    blockers, warnings = [], []
    if (volume.get("status") or "") not in ("available", "in-use"):
        blockers.append("磁盘状态为 %s，仅 available/in-use 可创建快照" % volume.get("status"))
    warnings.append("快照按存储容量计费，长期保留会产生持续费用")
    params = [("snapshot.volume_id", args.volume), ("snapshot.name", name)]
    if args.description:
        params.append(("snapshot.description", args.description))
    if args.force:
        params.append(("snapshot.force", "true"))
    command = build_command("EVS", "CreateSnapshot", params, ctx.region, wrap=False)
    rollback = "删除快照请在 EVS 侧删除（本技能不负责快照删除）：hcloud EVS DeleteSnapshot"
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "EVS", "CreateSnapshot", params)
    print_done(action, result, rollback)
    return EXIT_OK


# --------------------------------------------------------------------------
# NIC domain
# --------------------------------------------------------------------------
def cmd_nic_list(ctx, args):
    interfaces = list_interfaces(ctx, args.server)
    server = get_server(ctx, args.server)
    primary = server_primary_port_ids(server)
    rows = []
    for nic in interfaces:
        fixed_ips = nic.get("fixed_ips") or []
        row = {
            "port_id": nic.get("port_id"),
            "mac": nic.get("mac_addr"),
            "net_id": nic.get("net_id"),
            "ips": [ip.get("ip_address") for ip in fixed_ips if ip.get("ip_address")],
            "subnet_ids": [ip.get("subnet_id") for ip in fixed_ips if ip.get("subnet_id")],
            "state": nic.get("port_state"),
            "role": "primary" if nic.get("port_id") in primary else "secondary",
        }
        if args.detail and nic.get("port_id"):
            port = show_port(ctx, nic["port_id"])
            row["vpc_id"] = port.get("vpc_id")
            row["security_groups"] = port.get("security_groups") or []
        rows.append(row)
    if ctx.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return EXIT_OK
    columns = [("网卡/端口ID", "port_id"), ("MAC", "mac"), ("IP", "ips"), ("子网", "subnet_ids"), ("状态", "state"), ("角色", "role")]
    if args.detail:
        columns += [("VPC", "vpc_id"), ("安全组", "security_groups")]
    print("ECS %s 网卡（%d 张）" % (args.server, len(rows)))
    print_table(rows, columns)
    capacity = nic_capacity(ctx, args.server)
    print("剩余可挂载网卡: %s" % capacity.get("free_nic"))
    return EXIT_OK


def cmd_nic_show(ctx, args):
    port = show_port(ctx, args.port)
    if ctx.json:
        print(json.dumps(port, ensure_ascii=False, indent=2))
        return EXIT_OK
    print("网卡 %s  %s" % (port.get("id"), port.get("name")))
    print("状态=%s MAC=%s VPC=%s 子网=%s 设备=%s(%s)" % (
        port.get("status"), port.get("mac_address"), port.get("vpc_id"), port.get("virsubnet_id"),
        port.get("device_id"), port.get("device_owner")))
    print("IP=%s 安全组=%s" % (
        ",".join((ip or {}).get("ip_address", "") for ip in (port.get("private_ips") or [])),
        ",".join(port.get("security_groups") or []) or "-"))
    return EXIT_OK


def cmd_nic_add(ctx, args):
    action = "为实例 %s 添加网卡（子网 %s）" % (args.server, args.subnet)
    server, state, blockers, warnings = _precheck_server_writable(ctx, args.server, "添加网卡")
    capacity = nic_capacity(ctx, args.server)
    free_nic = capacity.get("free_nic")
    if free_nic is not None and int(free_nic) < 1:
        blockers.append("网卡配额已用尽（free_nic=%s），请先释放其它网卡或申请配额" % free_nic)
    else:
        warnings.append("剩余可挂载网卡配额: %s（变更前已校验）" % free_nic)
    params = [("server_id", args.server), ("nics.1.subnet_id", args.subnet)]
    if args.ip:
        params.append(("nics.1.ip_address", args.ip))
    for index, sg in enumerate(args.security_group or [], start=1):
        params.append(("nics.1.security_groups.%d.id" % index, sg))
    command = build_command("ECS", "BatchAddServerNics", params, ctx.region, wrap=False)
    rollback = "删除新网卡（用返回的 port id）: nic delete --server %s --port <new-port-id> --confirm" % args.server
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "ECS", "BatchAddServerNics", params)
    print_done(action, result, rollback)
    return EXIT_OK


def cmd_nic_delete(ctx, args):
    action = "从实例 %s 删除网卡 %s" % (args.server, args.port)
    server, state, blockers, warnings = _precheck_server_writable(ctx, args.server, "删除网卡")
    if args.port in server_primary_port_ids(server):
        blockers.append("该端口是实例主网卡，API 拒绝删除（主网卡承载默认路由）")
    interfaces = {nic.get("port_id") for nic in list_interfaces(ctx, args.server)}
    if args.port not in interfaces:
        blockers.append("网卡 %s 不属于实例 %s" % (args.port, args.server))
    if state == "ACTIVE":
        warnings.append("实例在线：部分规格不支持在线删除网卡，失败时请先关机再重试")
    warnings.append("删除网卡会立即断开该网卡上的业务流量，并释放其 IP")
    params = [("server_id", args.server), ("nics.1.id", args.port)]
    command = build_command("ECS", "BatchDeleteServerNics", params, ctx.region, wrap=False)
    rollback = "重建网卡: nic add --server %s --subnet <subnet-id> --confirm（IP 可能变化）" % args.server
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "ECS", "BatchDeleteServerNics", params)
    print_done(action, result, rollback)
    return EXIT_OK


def cmd_nic_change(ctx, args):
    action = "更新实例 %s 网卡 %s 的 IP" % (args.server, args.port)
    server, state, blockers, warnings = _precheck_server_writable(ctx, args.server, "更新网卡 IP")
    if args.port in server_primary_port_ids(server):
        warnings.append("目标是主网卡：IP 变更会影响实例默认出站路由")
    if not args.ipv6 and not (args.ip and args.subnet):
        blockers.append("IPv4 变更需要同时提供 --ip 与 --subnet；IPv6 变更使用 --ipv6")
    if args.ipv6 and args.ip:
        blockers.append("IPv4 与 IPv6 不能同时修改（API 约束）")
    params = [("server_id", args.server), ("port_id", args.port)]
    if args.ip:
        params += [("ip_address", args.ip), ("subnet_id", args.subnet)]
    if args.ipv6:
        params.append(("ipv6_address", args.ipv6))
    command = build_command("ECS", "ChangeServerNetworkInterface", params, ctx.region, wrap=False)
    rollback = "改回原 IP: nic change --server %s --port %s --ip <old-ip> --subnet <subnet-id> --confirm" % (
        args.server, args.port)
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "ECS", "ChangeServerNetworkInterface", params)
    print_done(action, result, rollback)
    return EXIT_OK


# --------------------------------------------------------------------------
# EIP domain
# --------------------------------------------------------------------------
def _resolve_eip_target_port(ctx, server_id, requested_port=None):
    """EIP binds to a NIC (port), not to the server id.

    The v3 AssociatePublicips API takes ``associate_instance_type=PORT`` and
    ``associate_instance_id=<port id>``; an ECS server id is only accepted after
    resolving it to one of its ports.
    """
    ports = _server_ports(ctx, server_id)
    if requested_port:
        match = [entry for entry in ports if entry[0] == requested_port]
        if not match:
            return None, "端口 %s 不属于实例 %s" % (requested_port, server_id)
        return requested_port, None
    primary = [port_id for port_id, is_primary in ports if is_primary]
    if len(primary) == 1:
        return primary[0], None
    if len(ports) == 1:
        return ports[0][0], None
    if not ports:
        return None, "实例 %s 没有可绑定的网卡" % server_id
    return None, "实例有 %d 张网卡，请用 --port 指定要绑定 EIP 的网卡" % len(ports)


def cmd_eip_list(ctx, args):
    if args.server:
        port_ids = {port_id for port_id, _ in _server_ports(ctx, args.server)}
        publicips = [
            eip for eip in list_publicips(ctx)
            if eip.get("associate_instance_id") in port_ids
            or (eip.get("vnic") or {}).get("port_id") in port_ids
        ]
    else:
        publicips = list_publicips(ctx)
    rows = []
    for eip in publicips:
        vnic = eip.get("vnic") or {}
        rows.append(
            {
                "id": eip.get("id"),
                "public_ip": eip.get("public_ip_address") or eip.get("public_ipv6_address"),
                "status": eip.get("status"),
                "type": eip.get("type"),
                "instance": eip.get("associate_instance_id") or vnic.get("instance_id"),
                "port_id": vnic.get("port_id") or eip.get("associate_instance_id"),
                "bandwidth": (eip.get("bandwidth") or {}).get("size"),
            }
        )
    if ctx.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return EXIT_OK
    print_table(
        rows,
        [("EIP ID", "id"), ("公网IP", "public_ip"), ("状态", "status"), ("类型", "type"),
         ("实例", "instance"), ("端口", "port_id"), ("带宽Mbps", "bandwidth")],
    )
    return EXIT_OK


def cmd_eip_associate(ctx, args):
    publicip = show_publicip(ctx, args.publicip)
    port_id, port_error = _resolve_eip_target_port(ctx, args.server, args.port)
    target = port_id or "<port-id>"
    action = "绑定 EIP %s 到实例 %s 的网卡 %s" % (
        publicip.get("public_ip_address") or args.publicip, args.server, target)
    blockers, warnings = [], []
    if port_error:
        blockers.append(port_error)
    if publicip.get("status") != "DOWN":
        blockers.append("EIP 状态为 %s，仅 DOWN（未绑定）可绑定到实例" % publicip.get("status"))
    if publicip.get("associate_instance_id"):
        blockers.append("EIP 已绑定到 %s" % publicip.get("associate_instance_id"))
    _, state, server_blockers, _ = _precheck_server_writable(ctx, args.server, "绑定 EIP")
    blockers.extend(server_blockers)
    if state == "ACTIVE":
        warnings.append("绑定后实例即刻获得公网入口，请确认安全组规则允许预期流量")
    params = [
        ("publicip_id", args.publicip),
        ("publicip.associate_instance_type", "PORT"),
        ("publicip.associate_instance_id", target),
    ]
    command = build_command("EIP", "AssociatePublicips", params, ctx.region, wrap=False)
    rollback = "解绑: eip disassociate --publicip %s --confirm" % args.publicip
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "EIP", "AssociatePublicips", params)
    print_done(action, result, rollback)
    return EXIT_OK


def cmd_eip_disassociate(ctx, args):
    publicip = show_publicip(ctx, args.publicip)
    action = "解绑 EIP %s" % (publicip.get("public_ip_address") or args.publicip)
    blockers, warnings = [], []
    instance = publicip.get("associate_instance_id")
    if not instance:
        blockers.append("EIP 当前未绑定任何实例")
    elif args.server:
        port_ids = {port_id for port_id, _ in _server_ports(ctx, args.server)}
        if instance not in port_ids:
            blockers.append("EIP 绑定的是 %s，不属于实例 %s 的网卡" % (instance, args.server))
    warnings.append("解绑会导致实例失去公网访问；EIP 资源本身保留（不会删除）")
    params = [("publicip_id", args.publicip)]
    command = build_command("EIP", "DisassociatePublicips", params, ctx.region, wrap=False)
    port_id = (publicip.get("vnic") or {}).get("port_id") or instance
    rollback = "重新绑定: eip associate --publicip %s --server %s%s --confirm" % (
        args.publicip,
        args.server or "<server-id>",
        (" --port %s" % port_id) if port_id else "",
    )
    gate = confirm_gate(args, action, blockers, command, warnings, rollback)
    if gate is not None:
        return gate
    result = run_hcloud(ctx, "EIP", "DisassociatePublicips", params)
    print_done(action, result, rollback)
    return EXIT_OK


# --------------------------------------------------------------------------
# security group domain
# --------------------------------------------------------------------------
def _server_ports(ctx, server_id):
    server = get_server(ctx, server_id)
    interfaces = list_interfaces(ctx, server_id)
    port_ids = [nic.get("port_id") for nic in interfaces if nic.get("port_id")]
    if not port_ids:
        port_ids = [nic.get("port_id") for nic in (server.get("network_interfaces") or []) if nic.get("port_id")]
    primary = server_primary_port_ids(server)
    return [(port_id, port_id in primary) for port_id in port_ids]


def cmd_sg_list(ctx, args):
    entries = []
    for port_id, is_primary in _server_ports(ctx, args.server):
        port = show_port(ctx, port_id)
        for sg_id in port.get("security_groups") or []:
            group = show_security_group(ctx, sg_id)
            entries.append(
                {
                    "port_id": port_id,
                    "nic_role": "primary" if is_primary else "secondary",
                    "subnet_id": port.get("virsubnet_id"),
                    "sg_id": sg_id,
                    "sg_name": group.get("name"),
                    "sg_description": group.get("description"),
                }
            )
    if ctx.json:
        print(json.dumps(entries, ensure_ascii=False, indent=2))
        return EXIT_OK
    print("ECS %s 安全组（按网卡）" % args.server)
    print_table(
        entries,
        [("端口", "port_id"), ("网卡", "nic_role"), ("子网", "subnet_id"),
         ("安全组ID", "sg_id"), ("名称", "sg_name"), ("描述", "sg_description")],
    )
    return EXIT_OK


def cmd_sg_rules(ctx, args):
    rules = list_security_group_rules(ctx, args.sg)
    if ctx.json:
        print(json.dumps(rules, ensure_ascii=False, indent=2))
        return EXIT_OK
    print_table(
        rules,
        [("规则ID", "id"), ("方向", "direction"), ("协议", "protocol"), ("端口", "multiport"),
         ("远端", "remote_ip_prefix"), ("动作", "action"), ("优先级", "priority"), ("启用", "enabled")],
    )
    return EXIT_OK


def cmd_sg_switch(ctx, args):
    target = _split_ids(args.security_groups)
    action = "切换实例 %s 的安全组为 %s" % (args.server, ",".join(target))
    blockers, warnings = [], []
    if not target:
        blockers.append("--security-groups 至少提供一个安全组 ID")
    _, state, server_blockers, _ = _precheck_server_writable(ctx, args.server, "切换安全组")
    blockers.extend(server_blockers)
    existing = {}
    for sg_id in target:
        group = show_security_group(ctx, sg_id)
        if not group:
            blockers.append("安全组 %s 不存在" % sg_id)
        existing[sg_id] = group.get("name")

    ports = _server_ports(ctx, args.server)
    if args.port:
        ports = [(pid, primary) for pid, primary in ports if pid == args.port]
        if not ports:
            blockers.append("端口 %s 不属于实例 %s" % (args.port, args.server))

    planned = []
    for port_id, is_primary in ports:
        port = show_port(ctx, port_id)
        current = list(port.get("security_groups") or [])
        add = [sg for sg in target if sg not in current]
        remove = [sg for sg in current if sg not in target]
        planned.append({"port_id": port_id, "primary": is_primary, "current": current, "add": add, "remove": remove})
        if is_primary:
            warnings.append("主网卡 %s 参与切换：误切换会直接导致实例断网/端口不通" % port_id)

    command = build_command(
        "VPC", "AddSecurityGroups",
        [("port_id", (planned[0]["port_id"] if planned else "<port-id>")),
         ("port.security_groups.1", (target[0] if target else "<sg-id>"))],
        ctx.region, wrap=False,
    )
    rollback = "切回原安全组: sg switch --server %s --security-groups %s --confirm --confirm-sg-change" % (
        args.server,
        ",".join(sorted({sg for item in planned for sg in item["current"]})) or "<original-sg-ids>",
    )

    if blockers:
        print_blocked(action, blockers)
        return EXIT_PRECHECK_BLOCKED
    if not args.confirm or not args.confirm_sg_change:
        print_preview(action, command, warnings, rollback)
        missing = []
        if not args.confirm:
            missing.append("--confirm")
        if not args.confirm_sg_change:
            missing.append("--confirm-sg-change")
        print("安全组切换是高风险操作，还需: %s" % " ".join(missing))
        for item in planned:
            print("  端口 %s: 增加=%s 移除=%s" % (item["port_id"], item["add"] or "-", item["remove"] or "-"))
        return EXIT_CONFIRM_REQUIRED

    results = []
    for item in planned:
        if item["add"]:
            add_params = [("port_id", item["port_id"])]
            for index, sg_id in enumerate(item["add"], start=1):
                add_params.append(("port.security_groups.%d" % index, sg_id))
            results.append(run_hcloud(ctx, "VPC", "AddSecurityGroups", add_params))
        if item["remove"]:
            remove_params = [("port_id", item["port_id"])]
            for index, sg_id in enumerate(item["remove"], start=1):
                remove_params.append(("port.security_groups.%d" % index, sg_id))
            results.append(run_hcloud(ctx, "VPC", "RemoveSecurityGroups", remove_params))
    print_done(action, {"ports": planned, "responses": results}, rollback)
    return EXIT_OK


# --------------------------------------------------------------------------
# topology
# --------------------------------------------------------------------------
def build_topology(ctx, server_id):
    server = get_server(ctx, server_id)
    state = (server.get("status") or "UNKNOWN").upper()
    interfaces = list_interfaces(ctx, server_id)
    primary_ports = server_primary_port_ids(server)

    vpcs = {vpc.get("id"): vpc for vpc in list_vpcs(ctx)}
    subnets_cache = {}
    security_groups_cache = {}

    nics = []
    for nic in interfaces:
        port_id = nic.get("port_id")
        port = show_port(ctx, port_id) if port_id else {}
        vpc_id = port.get("vpc_id")
        subnet_id = port.get("virsubnet_id")
        if vpc_id and vpc_id not in subnets_cache:
            subnets_cache[vpc_id] = {s.get("id"): s for s in list_subnets(ctx, vpc_id=vpc_id)}
        subnet = subnets_cache.get(vpc_id, {}).get(subnet_id) or {}
        sg_ids = port.get("security_groups") or []
        for sg_id in sg_ids:
            if sg_id not in security_groups_cache:
                security_groups_cache[sg_id] = show_security_group(ctx, sg_id)
        nics.append(
            {
                "port_id": port_id,
                "primary": port_id in primary_ports,
                "mac": nic.get("mac_addr") or port.get("mac_address"),
                "state": nic.get("port_state") or port.get("status"),
                "ip_addresses": [
                    (fixed or {}).get("ip_address") for fixed in (nic.get("fixed_ips") or []) if (fixed or {}).get("ip_address")
                ],
                "subnet_id": subnet_id,
                "subnet_name": subnet.get("name"),
                "subnet_cidr": subnet.get("cidr"),
                "vpc_id": vpc_id,
                "vpc_name": (vpcs.get(vpc_id) or {}).get("name"),
                "vpc_cidr": (vpcs.get(vpc_id) or {}).get("cidr"),
                "security_groups": [
                    {"id": sg_id, "name": (security_groups_cache.get(sg_id) or {}).get("name")}
                    for sg_id in sg_ids
                ],
            }
        )

    eips = []
    for eip in list_publicips(ctx, associate_instance_id=server_id):
        vnic = eip.get("vnic") or {}
        if eip.get("associate_instance_id") not in (None, "", server_id):
            continue
        eips.append(
            {
                "id": eip.get("id"),
                "public_ip": eip.get("public_ip_address") or eip.get("public_ipv6_address"),
                "status": eip.get("status"),
                "type": eip.get("type"),
                "port_id": vnic.get("port_id"),
                "private_ip": vnic.get("private_ip_address"),
                "bandwidth_mbps": (eip.get("bandwidth") or {}).get("size"),
            }
        )

    volumes_meta = {vol.get("id"): vol for vol in list_volumes(ctx, server_id=server_id)}
    blocks, capacity = list_block_devices(ctx, server_id)
    disks = []
    for attachment in list_volume_attachments(ctx, server_id):
        volume_id = attachment.get("volumeId")
        volume = volumes_meta.get(volume_id) or {}
        block = next((b for b in blocks if b.get("volumeId") == volume_id), {})
        disks.append(
            {
                "volume_id": volume_id,
                "device": attachment.get("device") or block.get("device"),
                "size_gb": volume.get("size"),
                "type": volume.get("volume_type"),
                "status": volume.get("status"),
                "system_disk": str(block.get("bootIndex")) == "0",
                "multiattach": volume.get("multiattach"),
            }
        )

    return {
        "server": {
            "id": server.get("id"),
            "name": server.get("name"),
            "status": state,
            "availability_zone": server.get("OS-EXT-AZ:availability_zone"),
            "private_ips": [
                addr.get("addr")
                for addresses in (server.get("addresses") or {}).values()
                for addr in addresses
                if addr.get("addr")
            ],
        },
        "nics": nics,
        "eips": eips,
        "disks": disks,
        "nic_capacity": capacity,
    }


def render_topology(tree):
    server = tree["server"]
    print("ECS %s  %s  [%s]  AZ=%s" % (server.get("id"), server.get("name"), server.get("status"),
                                       server.get("availability_zone")))
    grouped = {}
    for nic in tree["nics"]:
        grouped.setdefault((nic.get("vpc_id"), nic.get("vpc_name"), nic.get("vpc_cidr")), []).append(nic)
    if not grouped:
        print("└── 网络: (无网卡)")
    for (vpc_id, vpc_name, vpc_cidr), nics in grouped.items():
        print("├── VPC %s (%s) %s" % (vpc_name or "-", vpc_cidr or "-", vpc_id))
        for nic in nics:
            marker = "主网卡" if nic.get("primary") else "辅助网卡"
            sg_names = ",".join(sg.get("name") or sg.get("id") for sg in nic.get("security_groups")) or "-"
            print("│   ├── 子网 %s (%s)" % (nic.get("subnet_name") or "-", nic.get("subnet_cidr") or "-"))
            print("│   │   └── 网卡 %s [%s] IP=%s SG=%s" % (
                nic.get("port_id"), marker, ",".join(nic.get("ip_addresses")) or "-", sg_names))
    if tree["eips"]:
        for eip in tree["eips"]:
            print("├── EIP %s [%s] -> 端口 %s" % (eip.get("public_ip"), eip.get("status"), eip.get("port_id")))
    else:
        print("├── EIP: (未绑定)")
    print("└── 磁盘 (%d 块，剩余可挂载=%s)" % (len(tree["disks"]), (tree.get("nic_capacity") or {}).get("free_disk")))
    for disk in tree["disks"]:
        print("    ├── %s %s %sGB %s %s%s" % (
            disk.get("volume_id"), disk.get("device") or "-", disk.get("size_gb"),
            disk.get("type") or "-", disk.get("status") or "-",
            " (系统盘)" if disk.get("system_disk") else ""))


def cmd_topology(ctx, args):
    tree = build_topology(ctx, args.server)
    if ctx.json:
        print(json.dumps(tree, ensure_ascii=False, indent=2))
        return EXIT_OK
    render_topology(tree)
    return EXIT_OK


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def _split_ids(value):
    if not value:
        return []
    if isinstance(value, (list, tuple)):
        items = value
    else:
        items = re.split(r"[,\s]+", value)
    return [item.strip() for item in items if item and item.strip()]


def reject_nova_intent(argv):
    """Reject a deprecated nova request before argparse touches it."""
    for token in argv:
        if NOVA_BLACKLIST.match(token.lstrip("-")):
            raise GuardError(
                "rejected deprecated nova intent in arguments: %s" % token,
                "This skill never calls Nova* endpoints; use ECS/VPC/EIP v2/v3 operations.",
            )


def build_parser():
    parser = argparse.ArgumentParser(
        prog="ecs_mount.py",
        description="Manage data disks, NICs, EIPs, security groups and network topology of one Huawei Cloud ECS.",
    )
    parser.add_argument("--region", default=DEFAULT_REGION, help="region (default: %s)" % DEFAULT_REGION)
    parser.add_argument("--json", action="store_true", help="emit raw JSON instead of tables")
    parser.add_argument("--timeout", type=int, default=180, help="per-call timeout in seconds")
    parser.add_argument("--verbose", action="store_true", help="echo the constructed hcloud command")
    domains = parser.add_subparsers(dest="domain", required=True)

    def add_common(sub):
        sub.add_argument("--region", default=argparse.SUPPRESS)
        sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
        sub.add_argument("--timeout", type=int, default=argparse.SUPPRESS)
        sub.add_argument("--verbose", action="store_true", default=argparse.SUPPRESS)
        return sub

    def add_confirm(sub):
        sub.add_argument("--confirm", action="store_true", help="execute the change (without it the command is a preview)")
        return sub

    disk = domains.add_parser("disk", help="data disk domain (EVS + ECS block devices)")
    disk_sub = disk.add_subparsers(dest="action", required=True)

    p = add_common(disk_sub.add_parser("list", help="list disks attached to a server"))
    p.add_argument("--server", required=True)
    p.set_defaults(func=cmd_disk_list)

    p = add_common(disk_sub.add_parser("show", help="show one volume"))
    p.add_argument("--volume", required=True)
    p.set_defaults(func=cmd_disk_show)

    p = add_common(disk_sub.add_parser("snapshots", help="list snapshots"))
    p.add_argument("--volume")
    p.add_argument("--status")
    p.set_defaults(func=cmd_disk_snapshots)

    p = add_common(disk_sub.add_parser("show-snapshot", help="show one snapshot"))
    p.add_argument("--snapshot", required=True)
    p.set_defaults(func=cmd_disk_show_snapshot)

    p = add_common(disk_sub.add_parser("attach", help="attach a data disk"))
    p.add_argument("--server", required=True)
    p.add_argument("--volume", required=True)
    p.add_argument("--device")
    p.set_defaults(func=cmd_disk_attach)
    add_confirm(p)

    p = add_common(disk_sub.add_parser("detach", help="detach a data disk"))
    p.add_argument("--server", required=True)
    p.add_argument("--volume", required=True)
    p.add_argument("--delete-flag", action="store_true", help="also delete the volume (irreversible)")
    p.set_defaults(func=cmd_disk_detach)
    add_confirm(p)

    p = add_common(disk_sub.add_parser("batch-attach", help="attach one shared volume to many servers"))
    p.add_argument("--volume", required=True)
    p.add_argument("--servers", required=True)
    p.add_argument("--device")
    p.set_defaults(func=cmd_disk_batch_attach)
    add_confirm(p)

    p = add_common(disk_sub.add_parser("batch-detach", help="detach one shared volume from many servers"))
    p.add_argument("--volume", required=True)
    p.add_argument("--servers", required=True)
    p.set_defaults(func=cmd_disk_batch_detach)
    add_confirm(p)

    p = add_common(disk_sub.add_parser("resize", help="grow a volume online"))
    p.add_argument("--volume", required=True)
    p.add_argument("--size", type=int, required=True, help="new size in GiB")
    p.set_defaults(func=cmd_disk_resize)
    add_confirm(p)

    p = add_common(disk_sub.add_parser("snapshot", help="create a snapshot"))
    p.add_argument("--volume", required=True)
    p.add_argument("--name")
    p.add_argument("--description")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_disk_snapshot)
    add_confirm(p)

    nic = domains.add_parser("nic", help="NIC domain")
    nic_sub = nic.add_subparsers(dest="action", required=True)

    p = add_common(nic_sub.add_parser("list", help="list NICs of a server"))
    p.add_argument("--server", required=True)
    p.add_argument("--detail", action="store_true", help="enrich each NIC with VPC port details")
    p.set_defaults(func=cmd_nic_list)

    p = add_common(nic_sub.add_parser("show", help="show one NIC (VPC ShowPort)"))
    p.add_argument("--port", required=True)
    p.set_defaults(func=cmd_nic_show)

    p = add_common(nic_sub.add_parser("add", help="add a NIC"))
    p.add_argument("--server", required=True)
    p.add_argument("--subnet", required=True)
    p.add_argument("--ip")
    p.add_argument("--security-group", action="append")
    p.set_defaults(func=cmd_nic_add)
    add_confirm(p)

    p = add_common(nic_sub.add_parser("delete", help="delete a NIC (primary NIC is refused)"))
    p.add_argument("--server", required=True)
    p.add_argument("--port", required=True)
    p.set_defaults(func=cmd_nic_delete)
    add_confirm(p)

    p = add_common(nic_sub.add_parser("change", help="change the IP of a NIC"))
    p.add_argument("--server", required=True)
    p.add_argument("--port", required=True)
    p.add_argument("--ip")
    p.add_argument("--subnet")
    p.add_argument("--ipv6")
    p.set_defaults(func=cmd_nic_change)
    add_confirm(p)

    eip = domains.add_parser("eip", help="EIP domain")
    eip_sub = eip.add_subparsers(dest="action", required=True)

    p = add_common(eip_sub.add_parser("list", help="list EIPs (optionally of one server)"))
    p.add_argument("--server")
    p.set_defaults(func=cmd_eip_list)

    p = add_common(eip_sub.add_parser("associate", help="bind an EIP to a NIC of a server"))
    p.add_argument("--publicip", required=True)
    p.add_argument("--server", required=True)
    p.add_argument("--port", help="NIC/port to bind (default: the server's primary NIC)")
    p.set_defaults(func=cmd_eip_associate)
    add_confirm(p)

    p = add_common(eip_sub.add_parser("disassociate", help="unbind an EIP"))
    p.add_argument("--publicip", required=True)
    p.add_argument("--server")
    p.set_defaults(func=cmd_eip_disassociate)
    add_confirm(p)

    sg = domains.add_parser("sg", help="security group domain")
    sg_sub = sg.add_subparsers(dest="action", required=True)

    p = add_common(sg_sub.add_parser("list", help="list security groups bound to the server NICs"))
    p.add_argument("--server", required=True)
    p.set_defaults(func=cmd_sg_list)

    p = add_common(sg_sub.add_parser("rules", help="list rules of one security group"))
    p.add_argument("--sg", required=True)
    p.set_defaults(func=cmd_sg_rules)

    p = add_common(sg_sub.add_parser("switch", help="replace the security groups of the server NICs"))
    p.add_argument("--server", required=True)
    p.add_argument("--security-groups", required=True, help="comma separated target security group IDs")
    p.add_argument("--port", help="only switch this NIC (default: every NIC of the server)")
    p.set_defaults(func=cmd_sg_switch)
    add_confirm(p)
    p.add_argument("--confirm-sg-change", action="store_true", help="second acknowledgement required for a group switch")

    topo = domains.add_parser("topology", help="VPC -> subnet -> NIC -> security group -> EIP -> disk")
    p = add_common(topo)
    p.add_argument("--server", required=True)
    p.set_defaults(func=cmd_topology)

    return parser


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    try:
        reject_nova_intent(argv)
        args = parser.parse_args(argv)
    except GuardError as exc:
        print("[错误] %s" % exc.message, file=sys.stderr)
        if exc.hint:
            print("[提示] %s" % exc.hint, file=sys.stderr)
        return EXIT_ERROR

    ctx = argparse.Namespace(
        region=getattr(args, "region", DEFAULT_REGION),
        json=getattr(args, "json", False),
        timeout=getattr(args, "timeout", 180),
        verbose=getattr(args, "verbose", False),
        wrap=None,
    )
    try:
        return args.func(ctx, args)
    except MountError as exc:
        print("[错误] (%s) %s" % (exc.kind, exc.message), file=sys.stderr)
        if exc.hint:
            print("[提示] %s" % exc.hint, file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("[错误] interrupted", file=sys.stderr)
        return EXIT_ERROR
    except BrokenPipeError:
        # Piping into head/less closes stdout early; not an error.
        try:
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
        except OSError:
            pass
        return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())