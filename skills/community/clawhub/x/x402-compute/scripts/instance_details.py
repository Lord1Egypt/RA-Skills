#!/usr/bin/env python3
"""
x402Compute — Get details for a specific instance.

Usage:
  python instance_details.py <instance_id>
"""

import json
import sys

import requests

from compute_names import field, public_plan_id, public_region
from wallet_signing import create_compute_auth_headers

BASE_URL = "https://compute.x402layer.cc"


def get_instance_details(instance_id: str) -> dict:
    """Get details for a specific compute instance."""
    path = f"/compute/instances/{instance_id}"
    auth_headers = create_compute_auth_headers("GET", path)
    response = requests.get(
        f"{BASE_URL}/compute/instances/{instance_id}",
        headers=auth_headers,
        timeout=30,
    )

    if response.status_code != 200:
        return {"error": f"HTTP {response.status_code}", "response": response.text[:500]}

    data = response.json()
    order = data.get("order", data)

    print(f"Instance Details:")
    print(f"  ID:       {order.get('id', instance_id)}")
    print(f"  Status:   {order.get('status', 'unknown')}")
    print(f"  Plan:     {public_plan_id(field(order, 'plan')) or 'N/A'}")
    print(f"  Region:   {public_region(field(order, 'region')) or 'N/A'}")
    print(f"  IP:       {order.get('ip_address', 'pending')}")
    print(f"  Label:    {order.get('label', 'N/A')}")
    print(f"  Expires:  {order.get('expires_at', 'N/A')}")
    print(f"  Created:  {order.get('created_at', 'N/A')}")

    instance_ref = field(order, "instance_ref")
    if instance_ref:
        print(f"  Instance ref: {instance_ref}")

    # Credentials note
    if order.get("ip_address"):
        print("\n  🔐 Access:")
        print("     Use the SSH public key you provided at provisioning.")
    v6 = field(order, "v6_main_ip")
    if v6:
        print(f"     IPv6:     {v6}")

    return data


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python instance_details.py <instance_id>")
        sys.exit(1)

    result = get_instance_details(sys.argv[1])
    if "error" in result:
        print(json.dumps(result, indent=2))
        sys.exit(1)
