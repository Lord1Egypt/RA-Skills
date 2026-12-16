import importlib.util
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "install_antigravity_plugin.py"
SPEC = importlib.util.spec_from_file_location("install_antigravity_plugin", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class AntigravityPluginTests(unittest.TestCase):
    def test_installer_builds_valid_plugin_and_launches_mcp_studio(self):
        with TemporaryDirectory() as directory:
            tmp = Path(directory)
            plugin_dir = tmp / "human-writing"
            workspace_dir = tmp / "writing-ws"
            workspace_dir.mkdir()
            (workspace_dir / "chapter.md").write_text("雨落在窗台。", encoding="utf-8")

            installed = MODULE.install_antigravity_plugin(ROOT, plugin_dir)
            self.assertTrue((installed / "plugin.json").is_file())
            self.assertTrue((installed / "rules" / "AGENTS.md").is_file())
            self.assertTrue((installed / "skills" / "human-writing" / "SKILL.md").is_file())
            self.assertTrue((installed / "skills" / "fiction-craft" / "SKILL.md").is_file())
            self.assertTrue((installed / "skills" / "longform-studio" / "SKILL.md").is_file())
            self.assertTrue((installed / "humanwriting" / "studio_app.html").is_file())

            mcp_cfg = json.loads((installed / "mcp_config.json").read_text(encoding="utf-8"))
            server = mcp_cfg["mcpServers"]["human-writing"]
            args = [str(installed) if item == "${PLUGIN_ROOT}" else item for item in server["args"]]

            requests = "\n".join([
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "resources/list"}),
                json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "open_writing_studio", "arguments": {}}}),
            ]) + "\n"
            proc = subprocess.run(
                [server["command"], *args],
                cwd=workspace_dir,
                input=requests,
                text=True,
                encoding="utf-8",
                capture_output=True,
                check=True,
                timeout=20,
            )
            responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
            self.assertEqual(len(responses), 3)
            self.assertIn("resources", responses[0]["result"]["capabilities"])
            self.assertEqual(responses[1]["result"]["resources"][0]["uri"], "ui://human-writing/studio.html")
            studio_sc = responses[2]["result"]["structuredContent"]
            self.assertIn("chapter.md", studio_sc["state"]["files"])


if __name__ == "__main__":
    unittest.main()
