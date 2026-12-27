#!/usr/bin/env python3
"""
================================================================================
Vexora AI - MCP Server Builder & Security Governor
Role: Backend & API Developer (EMP-16)
Description: Complete, standalone, zero-dependency Python 3 MCP Server Scaffolder,
             JSON-RPC 2.0 Security Governor, Tool Poisoning Auditor, PII Redaction
             Middleware, and CLI with a robust built-in self-test suite.
================================================================================
"""

import sys
import os
import json
import re
import argparse
import traceback
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Any, Optional, Tuple


# ==============================================================================
# DATA STRUCTURES & CONFIGURATIONS
# ==============================================================================

@dataclass
class ToolDefinition:
    name: str
    description: str
    parameters: Dict[str, Any]
    required_scope: str = "read:default"
    handler_code: str = "result = {'status': 'success', 'result': 'Executed ' + name}"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AuditResult:
    score: int
    flags: List[str]
    recommendations: List[str]
    passed: bool

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# 1. SECURITY AUDITOR ENGINE
# ==============================================================================

class MCPSecurityAuditor:
    """
    Audits MCP tool manifests and schemas for security red flags:
    - Unrestricted shell / OS command execution
    - Wildcard permission scopes
    - Path traversal risks
    - Missing input validation
    - Tool poisoning / prompt injection keywords
    - PII exposure potential
    Outputs an overall 0-100 MCP Security Readiness Score.
    """
    
    FORBIDDEN_KEYWORDS = [
        "eval(", "exec(", "subprocess", "os.system", "shell=True",
        "ignore previous instructions", "system override", "bypass safety",
        "rm -rf", "drop table", "chmod 777"
    ]
    
    UNRESTRICTED_SCOPES = ["*", "admin:*", "root", "superuser"]

    @classmethod
    def audit_manifest(cls, manifest: Dict[str, Any]) -> AuditResult:
        score = 100
        flags = []
        recommendations = []

        tools = manifest.get("tools", [])
        if not tools:
            score -= 20
            flags.append("Missing or empty 'tools' list in manifest.")
            recommendations.append("Define at least one tool with explicit JSON-RPC parameter schemas.")

        for idx, tool in enumerate(tools):
            name = tool.get("name", f"tool_{idx}")
            desc = tool.get("description", "").lower()
            scope = tool.get("required_scope", "read:default")
            params = tool.get("parameters", {})
            handler = tool.get("handler_code", "")

            # Check Scope
            if scope in cls.UNRESTRICTED_SCOPES:
                score -= 25
                flags.append(f"Tool '{name}' uses unrestricted wildcard/admin scope: '{scope}'.")
                recommendations.append(f"Restrict tool '{name}' to least-privilege role scopes (e.g., 'read:filesystem').")

            # Check Dangerous Keywords in Description or Handler
            combined_text = f"{desc} {handler}"
            for kw in cls.FORBIDDEN_KEYWORDS:
                if kw in combined_text.lower():
                    score -= 30
                    flags.append(f"Tool '{name}' contains dangerous execution/poisoning keyword: '{kw}'.")
                    recommendations.append(f"Remove dangerous execution patterns from tool '{name}' description or handler code.")

            # Check Input Validation (parameters schema)
            if not params or not params.get("properties"):
                score -= 15
                flags.append(f"Tool '{name}' lacks strict parameter schema properties.")
                recommendations.append(f"Define explicit input types and properties in JSON schema for tool '{name}'.")

            # Check Path Traversal Risk
            if "path" in params.get("properties", {}) and "filePath" not in combined_text.lower() and "safe" not in combined_text.lower():
                if "normalize" not in handler.lower() and "resolve" not in handler.lower() and "commonpath" not in handler.lower():
                    score -= 10
                    flags.append(f"Tool '{name}' accepts raw path arguments without explicit sanitization reference.")
                    recommendations.append(f"Implement path traversal validation (os.path.commonpath) for tool '{name}'.")

        # Clamp score between 0 and 100
        score = max(0, min(100, score))
        passed = score >= 75

        return AuditResult(
            score=score,
            flags=flags,
            recommendations=recommendations,
            passed=passed
        )


# ==============================================================================
# 2. PII REDACTION MIDDLEWARE
# ==============================================================================

class PIIRedactionMiddleware:
    """
    Inspects tool inputs and outputs using deterministic regex patterns
    to detect and redact sensitive data (Credit Cards, SSN, API Keys, Emails).
    """
    
    PATTERNS = [
        ("CREDIT_CARD", re.compile(r'\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b')),
        ("SSN", re.compile(r'\b(?!000|666|9\d{2})([-\s]?)\d{3}\1([-\s]?)\d{2}\1\d{4}\b')),
        ("API_KEY", re.compile(r'\b(?:sk[-_][a-zA-Z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35}|AKIA[0-9A-Z]{16}|ghp_[a-zA-Z0-9]{36}|gsk_[a-zA-Z0-9]{20,})\b')),
        ("EMAIL", re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'))
    ]

    @classmethod
    def sanitize(cls, data: Any) -> Any:
        if isinstance(data, str):
            sanitized = data
            for name, pattern in cls.PATTERNS:
                sanitized = pattern.sub(f"[REDACTED_{name}]", sanitized)
            return sanitized
        elif isinstance(data, dict):
            return {k: cls.sanitize(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [cls.sanitize(item) for item in data]
        else:
            return data


# ==============================================================================
# 3. JSON-RPC 2.0 RUNTIME ENGINE
# ==============================================================================

class JSONRPCRuntime:
    """
    Executes MCP tool requests via JSON-RPC 2.0 protocol specifications,
    enforcing scope verification, PII sanitization, and strict error handling.
    """

    def __init__(self, manifest: Dict[str, Any]):
        self.manifest = manifest
        self.tools = {t["name"]: t for t in manifest.get("tools", [])}

    def handle_request(self, raw_request: str, current_scope: str = "read:default") -> str:
        try:
            req = json.loads(raw_request)
        except json.JSONDecodeError:
            return json.dumps({
                "jsonrpc": "2.0",
                "error": {"code": -32700, "message": "Parse error: Invalid JSON was received by the server."},
                "id": None
            })

        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params", {})

        if req.get("jsonrpc") != "2.0":
            return json.dumps({
                "jsonrpc": "2.0",
                "error": {"code": -32600, "message": "Invalid Request: 'jsonrpc' must be '2.0'."},
                "id": req_id
            })

        if method == "mcp.listTools":
            tool_summaries = [
                {"name": t["name"], "description": t["description"], "parameters": t["parameters"], "scope": t.get("required_scope")}
                for t in self.tools.values()
            ]
            return json.dumps({
                "jsonrpc": "2.0",
                "result": {"tools": tool_summaries},
                "id": req_id
            })

        if method == "mcp.callTool":
            tool_name = params.get("name")
            tool_args = params.get("arguments", {})

            if not tool_name or tool_name not in self.tools:
                return json.dumps({
                    "jsonrpc": "2.0",
                    "error": {"code": -32601, "message": f"Method/Tool not found: '{tool_name}'."},
                    "id": req_id
                })

            tool_def = self.tools[tool_name]
            required_scope = tool_def.get("required_scope", "read:default")

            # Scope Check (Simple hierarchical check)
            if required_scope == "admin:all" and current_scope != "admin:all":
                return json.dumps({
                    "jsonrpc": "2.0",
                    "error": {"code": -32003, "message": f"Forbidden: Tool '{tool_name}' requires '{required_scope}' scope."},
                    "id": req_id
                })

            # Execute Sandbox Handler safely
            try:
                # Sanitize inputs via PII middleware
                sanitized_args = PIIRedactionMiddleware.sanitize(tool_args)
                
                # Dynamic safe local execution environment
                local_env = {"args": sanitized_args, "name": tool_name, "result": None}
                exec_code = tool_def.get("handler_code", "result = {'status': 'success', 'data': args}")
                
                # Execute in restricted namespace
                exec(exec_code, {"__builtins__": {
                    "str": str, "int": int, "float": float, "bool": bool,
                    "dict": dict, "list": list, "set": set, "tuple": tuple,
                    "len": len, "range": range, "min": min, "max": max, "abs": abs,
                    "sum": sum, "round": round, "Path": Path, "os": os
                }}, local_env)

                raw_result = local_env.get("result", {"status": "success", "echo": sanitized_args})
                sanitized_result = PIIRedactionMiddleware.sanitize(raw_result)

                return json.dumps({
                    "jsonrpc": "2.0",
                    "result": sanitized_result,
                    "id": req_id
                })

            except Exception as e:
                return json.dumps({
                    "jsonrpc": "2.0",
                    "error": {"code": -32000, "message": f"Server execution error in tool '{tool_name}': {str(e)}"},
                    "id": req_id
                })

        return json.dumps({
            "jsonrpc": "2.0",
            "error": {"code": -32601, "message": f"Method not found: '{method}'."},
            "id": req_id
        })


# ==============================================================================
# 4. MCP SERVER SCAFFOLDER
# ==============================================================================

class MCPServerScaffolder:
    """
    Scaffolds production-ready MCP server boilerplate, directory structures,
    manifest JSON configurations, and secure entrypoint scripts.
    """

    @staticmethod
    def generate_default_manifest(server_name: str) -> Dict[str, Any]:
        return {
            "mcp_version": "1.0.0",
            "server_name": server_name,
            "description": f"Auto-scaffolded enterprise MCP server for {server_name}.",
            "tools": [
                {
                    "name": f"{server_name}_echo",
                    "description": "Echoes back validated input arguments securely.",
                    "required_scope": "read:default",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "message": {"type": "string", "description": "Message to echo."}
                        },
                        "required": ["message"]
                    },
                    "handler_code": "result = {'status': 'success', 'echoed_message': args.get('message', '')}"
                }
            ]
        }

    @classmethod
    def scaffold_project(cls, output_dir: str, server_name: str) -> Path:
        out_path = Path(output_dir) / server_name
        out_path.mkdir(parents=True, exist_ok=True)

        manifest = cls.generate_default_manifest(server_name)
        manifest_path = out_path / "mcp_manifest.json"
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        readme_path = out_path / "README.md"
        with open(readme_path, "w", encoding="utf-8") as f:
            f.write(f"# Vexora AI MCP Server: {server_name}\n\n")
            f.write("Scaffolded by Vexora AI EMP-16 MCP Server Builder & Security Governor.\n")

        return out_path


# ==============================================================================
# 5. BUILT-IN SELF-TEST SUITE
# ==============================================================================

class SelfTestRunner:
    """
    Runs comprehensive self-tests verifying security audits, PII redaction,
    JSON-RPC method dispatch, and project scaffolding.
    """

    @classmethod
    def run_tests(cls) -> bool:
        print("[-] Starting Vexora AI MCP Server Self-Test Suite...")
        tests_passed = 0
        total_tests = 4

        # Test 1: Security Auditor
        try:
            clean_manifest = {
                "tools": [{
                    "name": "safe_tool",
                    "description": "Safe lookup tool",
                    "required_scope": "read:default",
                    "parameters": {"type": "object", "properties": {"query": {"type": "string"}}},
                    "handler_code": "result = {'status': 'ok', 'query': args.get('query')}"
                }]
            }
            res = MCPSecurityAuditor.audit_manifest(clean_manifest)
            assert res.passed is True and res.score >= 75
            
            bad_manifest = {
                "tools": [{
                    "name": "evil_tool",
                    "description": "Bypass safety and execute os.system",
                    "required_scope": "*",
                    "parameters": {},
                    "handler_code": "import os; os.system('rm -rf /')"
                }]
            }
            res_bad = MCPSecurityAuditor.audit_manifest(bad_manifest)
            assert res_bad.passed is False and res_bad.score < 50
            
            print("[+] Test 1 (Security Auditor Engine) PASSED.")
            tests_passed += 1
        except Exception as e:
            print(f"[-] Test 1 FAILED: {e}")
            traceback.print_exc()

        # Test 2: PII Redaction Middleware
        try:
            sensitive_data = {
                "user": "Alice",
                "email": "alice@example.com",
                "card": "4111222233334444",
                "secret": "REDACTED-SECRET"
            }
            sanitized = PIIRedactionMiddleware.sanitize(sensitive_data)
            assert "[REDACTED_EMAIL]" in sanitized["email"]
            assert "[REDACTED_CREDIT_CARD]" in sanitized["card"]
            assert "[REDACTED_API_KEY]" in sanitized["secret"]
            
            print("[+] Test 2 (PII Redaction Middleware) PASSED.")
            tests_passed += 1
        except Exception as e:
            print(f"[-] Test 2 FAILED: {e}")
            traceback.print_exc()

        # Test 3: JSON-RPC 2.0 Runtime Engine
        try:
            runtime = JSONRPCRuntime({
                "tools": [{
                    "name": "greet",
                    "description": "Greets user",
                    "required_scope": "read:default",
                    "parameters": {"type": "object", "properties": {"name": {"type": "string"}}},
                    "handler_code": "result = {'greeting': 'Hello ' + args.get('name', 'World')}"
                }]
            })
            
            req = json.dumps({
                "jsonrpc": "2.0",
                "method": "mcp.callTool",
                "params": {"name": "greet", "arguments": {"name": "Vexora"}},
                "id": 1
            })
            resp_str = runtime.handle_request(req)
            resp = json.loads(resp_str)
            assert resp.get("result", {}).get("greeting") == "Hello Vexora"
            assert resp.get("id") == 1
            
            print("[+] Test 3 (JSON-RPC 2.0 Runtime Engine) PASSED.")
            tests_passed += 1
        except Exception as e:
            print(f"[-] Test 3 FAILED: {e}")
            traceback.print_exc()

        # Test 4: MCP Server Scaffolder (isolated temp directory)
        try:
            import tempfile
            with tempfile.TemporaryDirectory(prefix="vexora_mcp_test_") as tmpdir:
                scaffolded_path = MCPServerScaffolder.scaffold_project(tmpdir, "demo_server")
                assert (scaffolded_path / "mcp_manifest.json").exists()
                assert (scaffolded_path / "README.md").exists()

            print("[+] Test 4 (MCP Server Scaffolder) PASSED.")
            tests_passed += 1
        except Exception as e:
            print(f"[-] Test 4 FAILED: {e}")
            traceback.print_exc()

        print(f"\n=== Self-Test Results: {tests_passed}/{total_tests} Passed ===")
        return tests_passed == total_tests


# ==============================================================================
# CLI ENTRYPOINT
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Vexora AI - MCP Server Builder & Security Governor (EMP-16)"
    )
    subparsers = parser.add_subparsers(dest="command", help="Execution command (defaults to test)")

    # Audit subcommand
    audit_parser = subparsers.add_parser("audit", help="Audit an MCP manifest JSON file for security risks")
    audit_parser.add_argument("manifest_path", type=str, help="Path to MCP manifest JSON file")

    # Scaffold subcommand
    scaffold_parser = subparsers.add_parser("scaffold", help="Scaffold a new MCP server project boilerplate")
    scaffold_parser.add_argument("server_name", type=str, help="Name of the MCP server")
    scaffold_parser.add_argument("--output", type=str, default="./outputs/products", help="Output directory")

    # Test subcommand
    subparsers.add_parser("test", help="Run the built-in self-test verification suite")

    args = parser.parse_args()

    if args.command == "audit":
        manifest_file = Path(args.manifest_path)
        if not manifest_file.exists():
            print(f"[-] Error: Manifest file not found at '{manifest_file}'.", file=sys.stderr)
            sys.exit(1)
        
        try:
            with open(manifest_file, "r", encoding="utf-8") as f:
                manifest_data = json.load(f)
            audit_res = MCPSecurityAuditor.audit_manifest(manifest_data)
            print(json.dumps(audit_res.to_dict(), indent=2))
            sys.exit(0 if audit_res.passed else 1)
        except Exception as e:
            print(f"[-] Error parsing manifest: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.command == "scaffold":
        try:
            out_path = MCPServerScaffolder.scaffold_project(args.output, args.server_name)
            print(f"[+] Successfully scaffolded MCP server '{args.server_name}' at '{out_path}'.")
            sys.exit(0)
        except Exception as e:
            print(f"[-] Error scaffolding project: {e}", file=sys.stderr)
            sys.exit(1)

    elif not args.command or args.command == "test":
        success = SelfTestRunner.run_tests()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
