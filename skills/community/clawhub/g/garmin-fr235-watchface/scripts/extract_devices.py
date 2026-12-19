# -*- coding: utf-8 -*-
"""Extract the devices.xml embedded in monkeybrains.jar (reference only).

Usage:
    python extract_devices.py <monkeybrains.jar> [OUTPUT_XML]

The embedded devices.xml lists device ids / API levels (e.g. fr235, API 1.4)
but passing it to the compiler via -u did NOT satisfy device lookup in practice.
Use it only to confirm device id/capabilities. The working device JSON comes from
devices.tar.gz (see references/toolchain.md).
"""
import sys, zipfile

jar = sys.argv[1] if len(sys.argv) > 1 else 'sdk/bin/monkeybrains.jar'
out = sys.argv[2] if len(sys.argv) > 2 else 'devices_internal.xml'
z = zipfile.ZipFile(jar)
data = z.read('com/garmin/monkeybrains/devices/devices.xml')
open(out, 'wb').write(data)
print('devices.xml size:', len(data), '-> ', out)
