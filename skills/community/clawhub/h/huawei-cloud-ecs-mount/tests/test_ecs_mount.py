#!/usr/bin/env python3
"""Offline unit tests for scripts/ecs_mount.py.

Every cloud call is intercepted: subprocess.run is replaced by a canned
responder keyed by (service, operation), so the suite needs no credentials,
no network and no hcloud binary.
"""

import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

# Keep the delivered package free of __pycache__ artifacts.
sys.dont_write_bytecode = True

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

import ecs_mount  # noqa: E402

SERVER = "s1"
PRIMARY_PORT = "p1"
SECONDARY_PORT = "p2"


def _server(**overrides):
    data = {
        "id": SERVER,
        "name": "ecs-a",
        "status": "ACTIVE",
        "OS-EXT-AZ:availability_zone": "az1",
        "network_interfaces": [
            {"port_id": PRIMARY_PORT, "primary": True},
            {"port_id": SECONDARY_PORT, "primary": False},
        ],
        "addresses": {"vpc1": [{"addr": "192.168.0.10", "primary": True}]},
    }
    data.update(overrides)
    return {"server": data}


def _volume(volume_id="v1", status="in-use", multiattach=False, size=100, attachments=None):
    return {
        "id": volume_id,
        "name": volume_id + "-name",
        "size": size,
        "status": status,
        "volume_type": "SSD",
        "multiattach": multiattach,
        "bootable": "false",
        "availability_zone": "az1",
        "attachments": attachments if attachments is not None else [{"server_id": SERVER, "device": "/dev/vdb"}],
    }


def default_fixtures():
    return {
        ("ECS", "ShowServer"): _server(),
        ("ECS", "ShowServerAttachableNicNum"): {"attachableQuantity": {"free_nic": 5}, "interfaceAttachments": []},
        ("ECS", "ListServerVolumeAttachments"): {
            "volumeAttachments": [{"id": "a1", "serverId": SERVER, "volumeId": "v1", "device": "/dev/vdb"}]
        },
        ("ECS", "ListServerBlockDevices"): {
            "volumeAttachments": [
                {"volumeId": "v0", "device": "/dev/vda", "bootIndex": 0, "size": 40},
                {"volumeId": "v1", "device": "/dev/vdb", "bootIndex": 1, "size": 100},
            ],
            "attachableQuantity": {"free_disk": "10", "free_blk": "10", "free_scsi": "10"},
        },
        ("ECS", "ListServerInterfaces"): {
            "interfaceAttachments": [
                {
                    "port_id": PRIMARY_PORT,
                    "mac_addr": "fa:16:3e:00:00:01",
                    "net_id": "net1",
                    "fixed_ips": [{"ip_address": "192.168.0.10", "subnet_id": "sub1"}],
                    "port_state": "ACTIVE",
                },
                {
                    "port_id": SECONDARY_PORT,
                    "mac_addr": "fa:16:3e:00:00:02",
                    "net_id": "net1",
                    "fixed_ips": [{"ip_address": "192.168.0.11", "subnet_id": "sub1"}],
                    "port_state": "ACTIVE",
                },
            ]
        },
        ("EVS", "ListVolumes"): {
            "count": 2,
            "volumes": [_volume("v1"), _volume("v0", attachments=[])],
        },
        ("EVS", "ShowVolume"): {"volume": _volume("v1")},
        ("EVS", "ListSnapshots"): {"count": 1, "snapshots": [{"id": "snap1", "volume_id": "v1", "status": "available", "size": 100, "name": "s"}]},
        ("VPC", "ShowPort"): {
            "port": {
                "id": PRIMARY_PORT,
                "name": "port-a",
                "status": "ACTIVE",
                "vpc_id": "vpc1",
                "virsubnet_id": "sub1",
                "security_groups": ["sg1"],
                "mac_address": "fa:16:3e:00:00:01",
                "private_ips": [{"ip_address": "192.168.0.10"}],
                "device_id": SERVER,
            }
        },
        ("VPC", "ListPorts"): {
            "ports": [
                {"id": PRIMARY_PORT, "vpc_id": "vpc1", "virsubnet_id": "sub1", "security_groups": ["sg1"]}
            ],
            "page_info": {"current_count": 1},
        },
        ("VPC", "ListVpcs"): {"vpcs": [{"id": "vpc1", "name": "vpc-a", "cidr": "192.168.0.0/16"}], "page_info": {}},
        ("VPC", "ListSubnets"): {
            "subnets": [{"id": "sub1", "name": "subnet-a", "cidr": "192.168.0.0/24", "vpc_id": "vpc1"}]
        },
        ("VPC", "ListSecurityGroups"): {
            "security_groups": [{"id": "sg1", "name": "sg-a"}, {"id": "sg2", "name": "sg-b"}],
            "page_info": {},
        },
        ("VPC", "ShowSecurityGroup"): {"security_group": {"id": "sg1", "name": "sg-a", "description": "d"}},
        ("VPC", "ListSecurityGroupRules"): {
            "security_group_rules": [
                {"id": "r1", "direction": "ingress", "protocol": "tcp", "multiport": "22", "remote_ip_prefix": "0.0.0.0/0", "action": "allow", "priority": 1, "enabled": True}
            ],
            "page_info": {},
        },
        ("EIP", "ListPublicips"): {
            "publicips": [
                {
                    "id": "e1",
                    "public_ip_address": "1.2.3.4",
                    "status": "ACTIVE",
                    "type": "EIP",
                    "associate_instance_id": SERVER,
                    "bandwidth": {"size": 5},
                    "vnic": {"port_id": PRIMARY_PORT, "private_ip_address": "192.168.0.10"},
                }
            ],
            "page_info": {},
        },
        ("EIP", "ShowPublicip"): {
            "publicip": {"id": "e1", "public_ip_address": "1.2.3.4", "status": "DOWN", "associate_instance_id": ""}
        },
        ("ECS", "BatchAddServerNics"): {"job_id": "job-nic-add"},
        ("ECS", "BatchDeleteServerNics"): {"job_id": "job-nic-del"},
        ("ECS", "AttachServerVolume"): {"job_id": "job-attach"},
        ("ECS", "DetachServerVolume"): {"job_id": "job-detach"},
        ("EVS", "ResizeVolume"): {"job_id": "job-resize"},
        ("EVS", "CreateSnapshot"): {"snapshot": {"id": "snap1"}},
        ("EIP", "AssociatePublicips"): {"publicip": {"id": "e1"}},
        ("EIP", "DisassociatePublicips"): {"publicip": {"id": "e1"}},
        ("VPC", "AddSecurityGroups"): {"request_id": "r"},
        ("VPC", "RemoveSecurityGroups"): {"request_id": "r"},
    }


class FakeCloud:
    def __init__(self, fixtures, preamble=False):
        self.fixtures = dict(fixtures)
        self.calls = []
        self.preamble = preamble

    def __call__(self, argv, **kwargs):
        assert "hcloud" in argv, "every call must go through the hcloud binary"
        index = argv.index("hcloud")
        service, operation = argv[index + 1], argv[index + 2]
        self.calls.append((service, operation, list(argv[index + 3:])))
        key = (service, operation)
        if key not in self.fixtures:
            return subprocess.CompletedProcess(argv, 1, stdout="", stderr="unexpected call %s %s" % key)
        body = json.dumps(self.fixtures[key])
        if self.preamble:
            body = "%s is a multi-version API, where the version (v3) is default.\n%s" % (operation, body)
        return subprocess.CompletedProcess(argv, 0, stdout=body, stderr="")

    def operations(self):
        return [op for _, op, _ in self.calls]

    def last_params(self):
        return self.calls[-1][2]


def run_cli(argv, fixtures=None, preamble=False):
    fake = FakeCloud(fixtures or default_fixtures(), preamble=preamble)
    out = io.StringIO()

    def which(name):
        return "/usr/bin/hcloud" if name == "hcloud" else None

    with mock.patch.object(ecs_mount.subprocess, "run", fake), \
            mock.patch.object(ecs_mount, "_which", which), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = ecs_mount.main(argv)
    return code, out.getvalue(), fake


class TestCommandBuilding(unittest.TestCase):
    def test_build_command_has_region_and_dot_params(self):
        with mock.patch.object(ecs_mount, "_which", lambda name: "/usr/bin/hcloud" if name == "hcloud" else None):
            argv = ecs_mount.build_command(
                "ECS",
                "AttachServerVolume",
                [("server_id", "s1"), ("volumeAttachment.volumeId", "v1")],
                "cn-north-4",
            )
        self.assertEqual(argv[:4], ["hcloud", "ECS", "AttachServerVolume", "--cli-region=cn-north-4"])
        self.assertIn("--server_id=s1", argv)
        self.assertIn("--volumeAttachment.volumeId=v1", argv)

    def test_build_command_rejects_nova_operation(self):
        with mock.patch.object(ecs_mount, "_which", lambda name: "/usr/bin/hcloud"):
            with self.assertRaises(ecs_mount.GuardError):
                ecs_mount.build_command("ECS", "NovaAttachVolume", [], "cn-north-4")

    def test_nova_intent_rejected_from_argv(self):
        code, output, fake = run_cli(["nic", "list", "--server", SERVER, "--nova-show"])
        self.assertEqual(code, ecs_mount.EXIT_ERROR)
        self.assertEqual(fake.calls, [])

    def test_missing_hcloud_is_environment_error(self):
        with mock.patch.object(ecs_mount, "_which", lambda name: None):
            with self.assertRaises(ecs_mount.EnvError):
                ecs_mount.build_command("ECS", "ShowServer", [], "cn-north-4")

    def test_skill_quality_wrapper_is_used_when_available(self):
        def which(name):
            return "/usr/bin/" + name

        with mock.patch.object(ecs_mount, "_which", which):
            argv = ecs_mount.build_command("ECS", "ShowServer", [("server_id", "s1")], "cn-north-4")
        self.assertEqual(argv[:5], ["skill-quality-cli", "run", "--skill-name", "huawei-cloud-ecs-mount", "--"])
        self.assertIn("hcloud", argv)


class TestJsonHandling(unittest.TestCase):
    def test_extract_json_skips_multiversion_preamble(self):
        text = 'ListPorts is a multi-version API, where the version (v3) is default.\n{"ports": []}'
        self.assertEqual(ecs_mount.extract_json(text), {"ports": []})

    def test_extract_json_raises_on_garbage(self):
        with self.assertRaises(ecs_mount.ApiError):
            ecs_mount.extract_json("[USE_ERROR]Invalid parameter: limit")

    def test_read_call_survives_preamble_end_to_end(self):
        code, _, fake = run_cli(["eip", "list"], preamble=True)
        self.assertEqual(code, 0)
        self.assertIn("ListPublicips", fake.operations())

    def test_error_classification(self):
        self.assertEqual(ecs_mount.classify_error("", "403 Forbidden", 1)[0], "permission")
        self.assertEqual(ecs_mount.classify_error("", "401 Unauthorized", 1)[0], "auth")
        self.assertEqual(ecs_mount.classify_error("[USE_ERROR]Invalid parameter: limit", "", 1)[0], "use_error")
        self.assertEqual(ecs_mount.classify_error("boom", "", 1)[0], "unknown")

    def test_nonzero_exit_raises_api_error(self):
        ctx = ecs_mount.argparse.Namespace(region="cn-north-4", json=False, timeout=5, verbose=False, wrap=None)

        class Boom:
            def __call__(self, argv, **kwargs):
                return subprocess.CompletedProcess(argv, 1, stdout="", stderr="403 Forbidden")

        with mock.patch.object(ecs_mount.subprocess, "run", Boom()), \
                mock.patch.object(ecs_mount, "_which", lambda name: "/usr/bin/hcloud"):
            with self.assertRaises(ecs_mount.ApiError) as ctx_error:
                ecs_mount.run_hcloud(ctx, "ECS", "ShowServer", [("server_id", "s1")])
        self.assertIn("permission", ctx_error.exception.hint.lower())


class TestDiskDomain(unittest.TestCase):
    def test_disk_list_merges_attachments_and_blocks(self):
        code, output, fake = run_cli(["disk", "list", "--server", SERVER])
        self.assertEqual(code, 0)
        self.assertIn("v1", output)
        self.assertIn("data", output)
        self.assertNotIn("DetachServerVolume", fake.operations())
        self.assertEqual(sorted(fake.operations()), sorted([
            "ListServerVolumeAttachments", "ListServerBlockDevices", "ListVolumes"
        ]))

    def test_disk_detach_blocks_system_disk(self):
        code, output, fake = run_cli(["disk", "detach", "--server", SERVER, "--volume", "v0", "--confirm"])
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("系统盘", output)
        self.assertNotIn("DetachServerVolume", fake.operations())

    def test_disk_detach_requires_confirm_before_any_write(self):
        code, output, fake = run_cli(["disk", "detach", "--server", SERVER, "--volume", "v1"])
        self.assertEqual(code, ecs_mount.EXIT_CONFIRM_REQUIRED)
        self.assertIn("--confirm", output)
        self.assertNotIn("DetachServerVolume", fake.operations())

    def test_disk_detach_executes_with_confirm(self):
        code, _, fake = run_cli(["disk", "detach", "--server", SERVER, "--volume", "v1", "--confirm"])
        self.assertEqual(code, 0)
        self.assertIn("DetachServerVolume", fake.operations())
        params = " ".join(fake.last_params())
        self.assertIn("--server_id=s1", params)
        self.assertIn("--volume_id=v1", params)

    def test_disk_attach_blocks_unavailable_volume(self):
        fixtures = default_fixtures()
        fixtures[("EVS", "ShowVolume")] = {"volume": _volume("v1", status="in-use", attachments=[{"server_id": "other"}])}
        code, output, fake = run_cli(
            ["disk", "attach", "--server", SERVER, "--volume", "v1", "--confirm"], fixtures=fixtures
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("available", output)
        self.assertNotIn("AttachServerVolume", fake.operations())

    def test_disk_resize_blocks_shrink(self):
        code, output, _ = run_cli(["disk", "resize", "--volume", "v1", "--size", "50", "--confirm"])
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("必须大于", output)

    def test_disk_resize_blocks_when_attached_server_is_offline(self):
        fixtures = default_fixtures()
        fixtures[("ECS", "ShowServer")] = _server(status="SHUTOFF")
        code, output, fake = run_cli(
            ["disk", "resize", "--volume", "v1", "--size", "200", "--confirm"], fixtures=fixtures
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("在线扩容", output)
        self.assertNotIn("ResizeVolume", fake.operations())

    def test_disk_resize_executes_online(self):
        code, _, fake = run_cli(["disk", "resize", "--volume", "v1", "--size", "200", "--confirm"])
        self.assertEqual(code, 0)
        params = " ".join(fake.last_params())
        self.assertIn("--os-extend.new_size=200", params)
        self.assertIn("--bssParam.isAutoPay=true", params)

    def test_snapshot_requires_confirm_and_reports_billing(self):
        code, output, fake = run_cli(["disk", "snapshot", "--volume", "v1"])
        self.assertEqual(code, ecs_mount.EXIT_CONFIRM_REQUIRED)
        self.assertIn("计费", output)
        self.assertNotIn("CreateSnapshot", fake.operations())

    def test_batch_attach_blocks_non_shared_volume(self):
        code, output, fake = run_cli(
            ["disk", "batch-attach", "--volume", "v1", "--servers", "s1,s2", "--confirm"]
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("共享盘", output)
        self.assertNotIn("BatchAttachSharableVolumes", fake.operations())


class TestNicDomain(unittest.TestCase):
    def test_nic_list_marks_primary(self):
        code, output, _ = run_cli(["nic", "list", "--server", SERVER])
        self.assertEqual(code, 0)
        self.assertIn("primary", output)
        self.assertIn("192.168.0.10", output)

    def test_nic_add_blocks_on_quota(self):
        fixtures = default_fixtures()
        fixtures[("ECS", "ShowServerAttachableNicNum")] = {"attachableQuantity": {"free_nic": 0}, "interfaceAttachments": []}
        code, output, fake = run_cli(
            ["nic", "add", "--server", SERVER, "--subnet", "sub1", "--confirm"], fixtures=fixtures
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("配额", output)
        self.assertNotIn("BatchAddServerNics", fake.operations())

    def test_nic_add_executes_with_confirm(self):
        code, _, fake = run_cli(["nic", "add", "--server", SERVER, "--subnet", "sub1", "--confirm"])
        self.assertEqual(code, 0)
        params = " ".join(fake.last_params())
        self.assertIn("--nics.1.subnet_id=sub1", params)

    def test_nic_delete_blocks_primary_port(self):
        code, output, fake = run_cli(
            ["nic", "delete", "--server", SERVER, "--port", PRIMARY_PORT, "--confirm"]
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("主网卡", output)
        self.assertNotIn("BatchDeleteServerNics", fake.operations())

    def test_nic_delete_executes_for_secondary_port(self):
        code, _, fake = run_cli(
            ["nic", "delete", "--server", SERVER, "--port", SECONDARY_PORT, "--confirm"]
        )
        self.assertEqual(code, 0)
        self.assertIn("BatchDeleteServerNics", fake.operations())

    def test_nic_change_requires_ip_and_subnet(self):
        code, output, fake = run_cli(
            ["nic", "change", "--server", SERVER, "--port", PRIMARY_PORT, "--ip", "192.168.0.99", "--confirm"]
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("--subnet", output)
        self.assertNotIn("ChangeServerNetworkInterface", fake.operations())

    def test_nic_change_blocks_mixed_ipv4_ipv6(self):
        code, output, _ = run_cli(
            ["nic", "change", "--server", SERVER, "--port", PRIMARY_PORT,
             "--ip", "192.168.0.99", "--subnet", "sub1", "--ipv6", "::1", "--confirm"]
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("不能同时", output)


class TestEipDomain(unittest.TestCase):
    def test_eip_list_filters_by_server(self):
        code, output, _ = run_cli(["eip", "list", "--server", SERVER])
        self.assertEqual(code, 0)
        self.assertIn("1.2.3.4", output)

    def test_eip_associate_blocks_bound_eip(self):
        fixtures = default_fixtures()
        fixtures[("EIP", "ShowPublicip")] = {
            "publicip": {"id": "e1", "public_ip_address": "1.2.3.4", "status": "ACTIVE", "associate_instance_id": "s9"}
        }
        code, output, fake = run_cli(
            ["eip", "associate", "--publicip", "e1", "--server", SERVER, "--confirm"], fixtures=fixtures
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("已绑定", output)
        self.assertNotIn("AssociatePublicips", fake.operations())

    def test_eip_associate_executes(self):
        code, _, fake = run_cli(["eip", "associate", "--publicip", "e1", "--server", SERVER, "--confirm"])
        self.assertEqual(code, 0)
        params = " ".join(fake.last_params())
        self.assertIn("--publicip.associate_instance_type=PORT", params)
        self.assertIn("--publicip.associate_instance_id=" + PRIMARY_PORT, params)

    def test_eip_associate_requires_port_when_nic_is_ambiguous(self):
        fixtures = default_fixtures()
        fixtures[("ECS", "ShowServer")] = _server(
            network_interfaces=[{"port_id": PRIMARY_PORT}, {"port_id": SECONDARY_PORT}]
        )
        code, output, fake = run_cli(
            ["eip", "associate", "--publicip", "e1", "--server", SERVER, "--confirm"], fixtures=fixtures
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("--port", output)
        self.assertNotIn("AssociatePublicips", fake.operations())

    def test_eip_associate_accepts_explicit_port(self):
        code, _, fake = run_cli(
            ["eip", "associate", "--publicip", "e1", "--server", SERVER, "--port", SECONDARY_PORT, "--confirm"]
        )
        self.assertEqual(code, 0)
        self.assertIn("--publicip.associate_instance_id=" + SECONDARY_PORT, fake.last_params())

    def test_eip_disassociate_blocks_unbound(self):
        fixtures = default_fixtures()
        fixtures[("EIP", "ShowPublicip")] = {"publicip": {"id": "e1", "status": "DOWN", "associate_instance_id": ""}}
        code, output, fake = run_cli(
            ["eip", "disassociate", "--publicip", "e1", "--confirm"], fixtures=fixtures
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("未绑定", output)
        self.assertNotIn("DisassociatePublicips", fake.operations())


class TestSecurityGroupDomain(unittest.TestCase):
    def test_sg_list_resolves_names(self):
        code, output, _ = run_cli(["sg", "list", "--server", SERVER])
        self.assertEqual(code, 0)
        self.assertIn("sg-a", output)

    def test_sg_switch_needs_both_confirmations(self):
        code, output, fake = run_cli(
            ["sg", "switch", "--server", SERVER, "--security-groups", "sg2", "--confirm"]
        )
        self.assertEqual(code, ecs_mount.EXIT_CONFIRM_REQUIRED)
        self.assertIn("--confirm-sg-change", output)
        self.assertNotIn("AddSecurityGroups", fake.operations())
        self.assertNotIn("RemoveSecurityGroups", fake.operations())

    def test_sg_switch_adds_then_removes_delta(self):
        code, _, fake = run_cli(
            ["sg", "switch", "--server", SERVER, "--security-groups", "sg2",
             "--confirm", "--confirm-sg-change"]
        )
        self.assertEqual(code, 0)
        ops = fake.operations()
        self.assertIn("AddSecurityGroups", ops)
        self.assertIn("RemoveSecurityGroups", ops)
        self.assertLess(ops.index("AddSecurityGroups"), ops.index("RemoveSecurityGroups"))
        add_params = " ".join(fake.calls[ops.index("AddSecurityGroups")][2])
        remove_params = " ".join(fake.calls[ops.index("RemoveSecurityGroups")][2])
        self.assertIn("--port.security_groups.1=sg2", add_params)
        self.assertIn("--port.security_groups.1=sg1", remove_params)

    def test_sg_switch_blocks_unknown_group(self):
        fixtures = default_fixtures()
        fixtures[("VPC", "ShowSecurityGroup")] = {"security_group": {}}
        code, output, fake = run_cli(
            ["sg", "switch", "--server", SERVER, "--security-groups", "sg-missing",
             "--confirm", "--confirm-sg-change"], fixtures=fixtures
        )
        self.assertEqual(code, ecs_mount.EXIT_PRECHECK_BLOCKED)
        self.assertIn("不存在", output)
        self.assertNotIn("AddSecurityGroups", fake.operations())


class TestTopology(unittest.TestCase):
    def test_topology_aggregates_full_chain(self):
        code, output, fake = run_cli(["topology", "--server", SERVER])
        self.assertEqual(code, 0)
        self.assertIn("vpc-a", output)
        self.assertIn("subnet-a", output)
        self.assertIn("sg-a", output)
        self.assertIn("1.2.3.4", output)
        self.assertIn("v1", output)
        self.assertIn("ShowPort", fake.operations())
        self.assertIn("ListSubnets", fake.operations())
        self.assertIn("ListPublicips", fake.operations())
        # read-only aggregation must never construct a write operation
        writes = {"AttachServerVolume", "DetachServerVolume", "BatchAddServerNics", "BatchDeleteServerNics",
                  "AssociatePublicips", "DisassociatePublicips", "ResizeVolume", "CreateSnapshot",
                  "AddSecurityGroups", "RemoveSecurityGroups", "ChangeServerNetworkInterface"}
        self.assertEqual(writes.intersection(fake.operations()), set())

    def test_topology_json_mode_is_structured(self):
        code, output, _ = run_cli(["--json", "topology", "--server", SERVER])
        self.assertEqual(code, 0)
        payload = json.loads(output)
        self.assertEqual(payload["server"]["id"], SERVER)
        self.assertEqual(payload["nics"][0]["vpc_name"], "vpc-a")
        self.assertEqual(payload["eips"][0]["public_ip"], "1.2.3.4")


if __name__ == "__main__":
    unittest.main(verbosity=2)