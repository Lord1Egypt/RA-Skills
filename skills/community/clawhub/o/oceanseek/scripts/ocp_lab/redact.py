"""Remove generated deployment passwords before persisting OBD console output."""

import sys
from pathlib import Path


def redact(config, source, destination):
    passwords = set()
    for component in ("oceanbase-ce", "obproxy-ce", "ocp-server-ce"):
        for key, value in config[component]["global"].items():
            if key.endswith("password"):
                if not isinstance(value, str) or not value or "\n" in value or "\r" in value:
                    raise ValueError("Missing or invalid deployment credential")
                passwords.add(value.encode())
    if not passwords:
        raise ValueError("Missing deployment credentials")
    ordered = sorted(passwords, key=len, reverse=True)
    for line in source:
        for value in ordered:
            line = line.replace(value, b"[redacted]")
        destination.write(line)
        destination.flush()


if __name__ == "__main__":
    import yaml

    redact(yaml.safe_load(Path("config.yaml").read_text()), sys.stdin.buffer, sys.stdout.buffer)
