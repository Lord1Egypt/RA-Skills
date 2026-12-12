#!/usr/bin/env python3
"""Refresh exact-product public quotes; keep specifications and floors immutable."""
import argparse
import base64
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import html as html_lib
import json
import math
import os
from pathlib import Path
import re
from statistics import median
import sys
import time
import unicodedata
from urllib.error import URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen
import uuid

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from data_loader import load_data_document

ROOT = Path(__file__).resolve().parents[1]
SOURCE_URL = "https://www.zhuangjimao.com/diy"
ENDPOINT = "https://www.zhuangjimao.com/api/goods/goodsList"
SECONDARY_SOURCE_URL = "https://qdiup.cn/diy_pjhq"
SEED = "liveiSYNHzN(3Z"
CATEGORIES = (
    ("cpu", "cpus", 1, 0),
    ("mb", "motherboards", 2, 0),
    ("memory", "memory", 3, 0),
    ("gpu", "gpus", 4, 0),
    ("storage", "storage", 5, 0),
    ("psu", "psus", 6, 0),
    ("cooler", "coolers", 7, 0),
    ("case", "cases", 8, 0),
    ("display", "displays", 9, 0),
    ("fan", "fans", 10, 25),
)
SECONDARY_CATEGORIES = {
    "cpu": ("cpus", "CPU"),
    "mb": ("motherboards", "主板"),
    "memory": ("memory", "内存"),
    "gpu": ("gpus", "显卡"),
    "storage": ("storage", "固态盘"),
    "psu": ("psus", "电源"),
    "cooler": ("coolers", "散热器"),
    "case": ("cases", "机箱"),
    "display": ("displays", "显示器"),
}
SECTIONS = {key: section for key, section, _, _ in CATEGORIES}
KEY_BY_SECTION = {section: key for key, section, _, _ in CATEGORIES}
CATALOGUE_STEMS = ("components", "cases", "displays")
CATALOGUES = ("components.json", "cases.json", "displays.json")
CACHE_NAME = "live_prices.json"
MAX_AGE = timedelta(days=3)
CPU_FORBIDDEN_RE = re.compile(r"二手|拆封|翻新|工程版|\bES\b|\bQS\b", re.IGNORECASE)
HASH_ID_SUFFIX_RE = re.compile(r"-[0-9a-f]{8}$")
SECONDARY_ITEM_RE = re.compile(
    r'data-fullname="([^"]+)"[^>]*>.*?data-original="([0-9]+(?:\.[0-9]+)?)"',
    re.S,
)
ISO_DATE_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
DUAL_VERIFIED_MAX_SPREAD_PCT = 12.0
SOURCE_DIVERGENCE_THRESHOLD_PCT = 30.0
SOURCE_TRAY_DIVERGENCE_THRESHOLD_PCT = 35.0

_BRAND_CANONICAL = {
    "技嘉": "GIGABYTE", "GIGABYTE": "GIGABYTE", "AORUS": "GIGABYTE",
    "微星": "MSI", "MSI": "MSI",
    "华硕": "ASUS", "ASUS": "ASUS", "ROG": "ASUS", "TUF": "ASUS",
    "七彩虹": "COLORFUL", "COLORFUL": "COLORFUL", "IGAME": "COLORFUL",
    "铭瑄": "MAXSUN", "MAXSUN": "MAXSUN",
    "影驰": "GALAX", "GALAX": "GALAX",
    "索泰": "ZOTAC", "ZOTAC": "ZOTAC",
    "耕升": "GAINWARD", "GAINWARD": "GAINWARD",
    "映众": "INNO3D", "INNO3D": "INNO3D",
    "盈通": "YESTON", "YESTON": "YESTON",
    "蓝宝石": "SAPPHIRE", "SAPPHIRE": "SAPPHIRE",
    "讯景": "XFX", "XFX": "XFX",
    "瀚铠": "VASTARMOR", "VASTARMOR": "VASTARMOR",
    "万丽": "MANLI", "MANLI": "MANLI",
    "华擎": "ASROCK", "ASROCK": "ASROCK",
    "撼与": "SPARKLE", "SPARKLE": "SPARKLE",
    "铭鑫": "MINGXIN", "磐镭": "PELADN", "磐雷": "PELADN",
    "艾尔莎": "ELSA", "昂达": "ONDA", "ONDA": "ONDA",
    "映泰": "BIOSTAR", "BIOSTAR": "BIOSTAR",
    "梅捷": "SOYO", "精粤": "JGINYUE", "翔升": "ASL",
    "雷克沙": "LEXAR", "LEXAR": "LEXAR",
    "铠侠": "KIOXIA", "KIOXIA": "KIOXIA",
    "金百达": "KINGBANK", "KINGBANK": "KINGBANK",
    "金士顿": "KINGSTON", "KINGSTON": "KINGSTON",
    "致态": "ZHITAI", "致钛": "ZHITAI", "ZHITAI": "ZHITAI",
    "三星": "SAMSUNG", "SAMSUNG": "SAMSUNG",
    "西部数据": "WD", "西数": "WD", "WD": "WD",
    "闪迪": "SANDISK", "SANDISK": "SANDISK",
    "宏碁": "ACER", "ACER": "ACER", "掠夺者": "ACER",
    "英睿达": "CRUCIAL", "CRUCIAL": "CRUCIAL",
    "海力士": "HYNIX", "SKHYNIX": "HYNIX", "SOLIDIGM": "SOLIDIGM",
    "爱国者": "AIGO", "AIGO": "AIGO",
    "梵想": "FANXIANG", "FANXIANG": "FANXIANG",
    "光威": "GLOWAY", "GLOWAY": "GLOWAY",
    "威刚": "ADATA", "ADATA": "ADATA",
    "佰维": "BIWIN", "BIWIN": "BIWIN",
    "科赋": "KLEVV", "KLEVV": "KLEVV",
    "朗科": "NETAC", "NETAC": "NETAC",
}
_SSD_SERIES_PATTERNS = (
    ("FURYRENEGADE", r"FURY\s*RENEGADE"),
    ("EXCERIAPLUSG3", r"EXCERIA\s*PLUS\s*G3"),
    ("TIPLUS7100S", r"TI\s*PLUS\s*7100S"),
    ("TIPLUS7100", r"TI\s*PLUS\s*7100"),
    ("TIPRO9000", r"TI\s*PRO\s*9000"),
    ("TIPRO7000", r"TI\s*PRO\s*7000"),
    ("990EVOPLUS", r"990\s*EVO\s*PLUS"),
    ("9100PRO", r"9100\s*PRO"),
    ("990PRO", r"990\s*PRO"),
    ("990EVO", r"990\s*EVO"),
    ("980PRO", r"980\s*PRO"),
    ("ARESPRO", r"ARES\s*PRO"),
    ("THORPRO", r"THOR\s*PRO"),
    ("S500PRO", r"S500\s*PRO"),
    ("M480PRO", r"M480\s*PRO"),
    ("M470PRO", r"M470\s*PRO"),
    ("P44PRO", r"P44\s*PRO"),
    ("SN850X", r"SN850X"),
    ("SN8100", r"SN8100"),
    ("SN7100", r"SN7100"),
    ("SN5000", r"SN5000"),
    ("SN770", r"SN770"),
    ("SN580", r"SN580"),
    ("KC3000", r"KC3000"),
    ("GM9000", r"GM9000"),
    ("GM7000", r"GM7000"),
    ("X570PRO", r"X570\s*PRO"),
    ("X570", r"X570"),
    ("SN5100", r"SN5100"),
    ("P7000Z", r"P7000Z"),
    ("P7000Y", r"P7000Y"),
    ("NV3500", r"NV3500"),
    ("NV7400", r"NV7400"),
    ("NM790", r"NM790"),
    ("NM710", r"NM710"),
    ("NM620", r"NM620"),
    ("TI600", r"TI\s*600"),
    ("KP270", r"KP270"),
    ("KP260", r"KP260"),
    ("KP230", r"KP230"),
    ("ARES", r"ARES"),
    ("THOR", r"THOR"),
    ("VD10", r"VD10"),
    ("SF10", r"SF10"),
    ("SD10", r"SD10"),
    ("SE10", r"SE10"),
    ("RC20", r"RC20"),
    ("RC10", r"RC10"),
    ("S790", r"S790"),
    ("S660", r"S660"),
    ("T705", r"T705"),
    ("T700", r"T700"),
    ("T500", r"T500"),
    ("GM9", r"GM9"),
    ("GM7", r"GM7"),
    ("P41", r"P41"),
    ("NV3", r"NV3"),
    ("NV2", r"NV2"),
)
_GPU_CHIP_RE = re.compile(
    r"(RTX\s*5090\s*D\s*V2|RTX\s*5090\s*D|RTX\s*50[56789]0\s*(?:TI|SUPER)?|"
    r"RTX\s*3060\s*TI|RX\s*90[67]0\s*(?:XT|GRE)?|ARC\s*B5[78]0)\b",
    re.IGNORECASE,
)
_GPU_VRAM_RE = re.compile(
    r"(?:^|[^A-Z0-9])(8|10|12|16|20|24|32|96)\s*G(?:B|D\d)?(?:$|[^A-Z0-9])",
    re.IGNORECASE,
)
_GPU_WHITE_RE = re.compile(r"白|WHITE|ICE|AERO|雪|冰|X3W|PURE|极地|SAKURA|花嫁|雪豹|月白")
_GPU_SERIES_TOKENS = (
    ("ASTRAL", ("ASTRAL", "夜神")),
    ("SUPRIM", ("SUPRIM", "超龙")),
    ("VANGUARD", ("VANGUARD", "神龙")),
    ("GAMINGTRIO", ("GAMING TRIO", "魔龙")),
    ("METALTOP", ("METALTOP", "金属大师")),
    ("BOOMSTAR", ("BOOMSTAR", "星曜")),
    ("HOF", ("HOF", "名人堂")),
    ("BLADE", ("魔刃", "圣刃", "BLADE")),
    ("GAMING", ("GAMING", "魔鹰")),
    ("VENTUS3X", ("VENTUS 3X", "VENTUS3X", "万图师3X")),
    ("VENTUS2X", ("VENTUS 2X", "VENTUS2X", "万图师2X")),
    ("SHADOW3X", ("SHADOW 3X", "SHADOW3X", "暗影3X")),
    ("SHADOW2X", ("SHADOW 2X", "SHADOW2X", "暗影2X")),
    ("INSPIRE3X", ("INSPIRE 3X", "INSPIRE3X", "硬派师3X")),
    ("INSPIRE2X", ("INSPIRE 2X", "INSPIRE2X")),
    ("WINDFORCE2", ("WF2", "WINDFORCE 2", "风魔双扇", "风魔MAX")),
    ("WINDFORCE", ("WINDFORCE", "WF3", "风魔")),
    ("AERO", ("AERO", "雪鹰")),
    ("EAGLE", ("EAGLE", "猎鹰")),
    ("MASTER", ("MASTER", "超级雕", "超级冰雕")),
    ("TUF", ("TUF",)),
    ("PRIME", ("PRIME", "大师")),
    ("DUAL", ("DUAL",)),
    ("STRIX", ("STRIX", "猛禽")),
    ("ULTRA", ("ULTRA",)),
    ("ADVANCED", ("ADVANCED",)),
    ("VULCAN", ("VULCAN", "火神")),
    ("BATTLEAX", ("BATTLEAX", "战斧")),
    ("PULSE", ("PULSE", "脉动")),
    ("PURE", ("PURE", "极地")),
    ("NITRO", ("NITRO", "超白金")),
    ("AMP", ("AMP",)),
    ("SOLID", ("SOLID",)),
    ("TWINEDGE", ("TWIN EDGE", "TWINEDGE")),
)
_MB_CHIPSET_RE = re.compile(
    r"(?:^|[^A-Z0-9])(X870E|X870|X670E|X670|B850M?|B840M?|B650E?M?|A620M?|"
    r"B550M?|Z890M?|Z790M?|B860M?|B760M?|H810M?|H610M?)(?:[^A-Z0-9]|$)"
)
_MB_STOP_WORDS = frozenset({
    "MOTHERBOARD", "MB", "MAINBOARD", "AMD", "INTEL",
    "LGA1700", "LGA1851", "AM5", "AM4", "MATX", "ATX", "ITX",
})

# ---------------------------------------------------------------------------
# Pure-stdlib AES-128-CBC decryptor (FIPS-197) for Node-free fallback
# ---------------------------------------------------------------------------
_SBOX = (
    0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76,
    0xCA, 0x82, 0xC9, 0x7D, 0xFA, 0x59, 0x47, 0xF0, 0xAD, 0xD4, 0xA2, 0xAF, 0x9C, 0xA4, 0x72, 0xC0,
    0xB7, 0xFD, 0x93, 0x26, 0x36, 0x3F, 0xF7, 0xCC, 0x34, 0xA5, 0xE5, 0xF1, 0x71, 0xD8, 0x31, 0x15,
    0x04, 0xC7, 0x23, 0xC3, 0x18, 0x96, 0x05, 0x9A, 0x07, 0x12, 0x80, 0xE2, 0xEB, 0x27, 0xB2, 0x75,
    0x09, 0x83, 0x2C, 0x1A, 0x1B, 0x6E, 0x5A, 0xA0, 0x52, 0x3B, 0xD6, 0xB3, 0x29, 0xE3, 0x2F, 0x84,
    0x53, 0xD1, 0x00, 0xED, 0x20, 0xFC, 0xB1, 0x5B, 0x6A, 0xCB, 0xBE, 0x39, 0x4A, 0x4C, 0x58, 0xCF,
    0xD0, 0xEF, 0xAA, 0xFB, 0x43, 0x4D, 0x33, 0x85, 0x45, 0xF9, 0x02, 0x7F, 0x50, 0x3C, 0x9F, 0xA8,
    0x51, 0xA3, 0x40, 0x8F, 0x92, 0x9D, 0x38, 0xF5, 0xBC, 0xB6, 0xDA, 0x21, 0x10, 0xFF, 0xF3, 0xD2,
    0xCD, 0x0C, 0x13, 0xEC, 0x5F, 0x97, 0x44, 0x17, 0xC4, 0xA7, 0x7E, 0x3D, 0x64, 0x5D, 0x19, 0x73,
    0x60, 0x81, 0x4F, 0xDC, 0x22, 0x2A, 0x90, 0x88, 0x46, 0xEE, 0xB8, 0x14, 0xDE, 0x5E, 0x0B, 0xDB,
    0xE0, 0x32, 0x3A, 0x0A, 0x49, 0x06, 0x24, 0x5C, 0xC2, 0xD3, 0xAC, 0x62, 0x91, 0x95, 0xE4, 0x79,
    0xE7, 0xC8, 0x37, 0x6D, 0x8D, 0xD5, 0x4E, 0xA9, 0x6C, 0x56, 0xF4, 0xEA, 0x65, 0x7A, 0xAE, 0x08,
    0xBA, 0x78, 0x25, 0x2E, 0x1C, 0xA6, 0xB4, 0xC6, 0xE8, 0xDD, 0x74, 0x1F, 0x4B, 0xBD, 0x8B, 0x8A,
    0x70, 0x3E, 0xB5, 0x66, 0x48, 0x03, 0xF6, 0x0E, 0x61, 0x35, 0x57, 0xB9, 0x86, 0xC1, 0x1D, 0x9E,
    0xE1, 0xF8, 0x98, 0x11, 0x69, 0xD9, 0x8E, 0x94, 0x9B, 0x1E, 0x87, 0xE9, 0xCE, 0x55, 0x28, 0xDF,
    0x8C, 0xA1, 0x89, 0x0D, 0xBF, 0xE6, 0x42, 0x68, 0x41, 0x99, 0x2D, 0x0F, 0xB0, 0x54, 0xBB, 0x16,
)
_INV_SBOX = [0] * 256
for _i, _v in enumerate(_SBOX):
    _INV_SBOX[_v] = _i
_INV_SBOX = tuple(_INV_SBOX)
_RCON = (0x00, 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36)


def _gmul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1B
        b >>= 1
    return p


def _build_inv_tables():
    t0, t1, t2, t3 = [], [], [], []
    for x in range(256):
        s = _INV_SBOX[x]
        b0 = _gmul(s, 0x0E)
        b1 = _gmul(s, 0x09)
        b2 = _gmul(s, 0x0D)
        b3 = _gmul(s, 0x0B)
        t0.append((b0 << 24) | (b1 << 16) | (b2 << 8) | b3)
        t1.append((b3 << 24) | (b0 << 16) | (b1 << 8) | b2)
        t2.append((b2 << 24) | (b3 << 16) | (b0 << 8) | b1)
        t3.append((b1 << 24) | (b2 << 16) | (b3 << 8) | b0)
    return tuple(t0), tuple(t1), tuple(t2), tuple(t3)


_TD0 = _TD1 = _TD2 = _TD3 = None


def _aes128_inv_round_keys(key_bytes):
    words = [int.from_bytes(key_bytes[i:i + 4], "big") for i in range(0, 16, 4)]
    for i in range(4, 44):
        temp = words[i - 1]
        if i % 4 == 0:
            temp = (
                (_SBOX[(temp >> 16) & 0xFF] << 24)
                | (_SBOX[(temp >> 8) & 0xFF] << 16)
                | (_SBOX[temp & 0xFF] << 8)
                | _SBOX[(temp >> 24) & 0xFF]
            ) ^ (_RCON[i // 4] << 24)
        words.append(words[i - 4] ^ temp)

    inv_keys = []
    # Round 0 uses final encryption key W[40..43] directly.
    inv_keys.append(tuple(words[40:44]))
    # Rounds 1..9 apply InvMixColumns to each 32-bit key word for equivalent inverse cipher.
    for r in range(9, 0, -1):
        rk = []
        for w in words[r * 4:(r + 1) * 4]:
            c0, c1, c2, c3 = (w >> 24) & 0xFF, (w >> 16) & 0xFF, (w >> 8) & 0xFF, w & 0xFF
            d0 = _gmul(c0, 0x0E) ^ _gmul(c1, 0x0B) ^ _gmul(c2, 0x0D) ^ _gmul(c3, 0x09)
            d1 = _gmul(c0, 0x09) ^ _gmul(c1, 0x0E) ^ _gmul(c2, 0x0B) ^ _gmul(c3, 0x0D)
            d2 = _gmul(c0, 0x0D) ^ _gmul(c1, 0x09) ^ _gmul(c2, 0x0E) ^ _gmul(c3, 0x0B)
            d3 = _gmul(c0, 0x0B) ^ _gmul(c1, 0x0D) ^ _gmul(c2, 0x09) ^ _gmul(c3, 0x0E)
            rk.append((d0 << 24) | (d1 << 16) | (d2 << 8) | d3)
        inv_keys.append(tuple(rk))
    inv_keys.append(tuple(words[0:4]))
    return tuple(inv_keys)


def _aes128_cbc_decrypt(ciphertext, key_bytes, iv_bytes):
    global _TD0, _TD1, _TD2, _TD3
    if not ciphertext or len(ciphertext) % 16 != 0:
        raise ValueError("Invalid encrypted price response")
    if _TD0 is None:
        _TD0, _TD1, _TD2, _TD3 = _build_inv_tables()
    td0, td1, td2, td3 = _TD0, _TD1, _TD2, _TD3
    inv_sbox = _INV_SBOX
    rkeys = _aes128_inv_round_keys(key_bytes)
    rk0, rk1, rk2, rk3, rk4, rk5, rk6, rk7, rk8, rk9, rk10 = rkeys
    p0 = int.from_bytes(iv_bytes[0:4], "big")
    p1 = int.from_bytes(iv_bytes[4:8], "big")
    p2 = int.from_bytes(iv_bytes[8:12], "big")
    p3 = int.from_bytes(iv_bytes[12:16], "big")
    out = bytearray(len(ciphertext))
    mv = memoryview(ciphertext)
    for offset in range(0, len(ciphertext), 16):
        c0 = int.from_bytes(mv[offset:offset + 4], "big")
        c1 = int.from_bytes(mv[offset + 4:offset + 8], "big")
        c2 = int.from_bytes(mv[offset + 8:offset + 12], "big")
        c3 = int.from_bytes(mv[offset + 12:offset + 16], "big")
        s0, s1, s2, s3 = c0 ^ rk0[0], c1 ^ rk0[1], c2 ^ rk0[2], c3 ^ rk0[3]
        for rk in (rk1, rk2, rk3, rk4, rk5, rk6, rk7, rk8, rk9):
            t0 = td0[(s0 >> 24) & 0xFF] ^ td1[(s3 >> 16) & 0xFF] ^ td2[(s2 >> 8) & 0xFF] ^ td3[s1 & 0xFF] ^ rk[0]
            t1 = td0[(s1 >> 24) & 0xFF] ^ td1[(s0 >> 16) & 0xFF] ^ td2[(s3 >> 8) & 0xFF] ^ td3[s2 & 0xFF] ^ rk[1]
            t2 = td0[(s2 >> 24) & 0xFF] ^ td1[(s1 >> 16) & 0xFF] ^ td2[(s0 >> 8) & 0xFF] ^ td3[s3 & 0xFF] ^ rk[2]
            t3 = td0[(s3 >> 24) & 0xFF] ^ td1[(s2 >> 16) & 0xFF] ^ td2[(s1 >> 8) & 0xFF] ^ td3[s0 & 0xFF] ^ rk[3]
            s0, s1, s2, s3 = t0, t1, t2, t3
        u0 = ((inv_sbox[(s0 >> 24) & 0xFF] << 24) | (inv_sbox[(s3 >> 16) & 0xFF] << 16) | (inv_sbox[(s2 >> 8) & 0xFF] << 8) | inv_sbox[s1 & 0xFF]) ^ rk10[0] ^ p0
        u1 = ((inv_sbox[(s1 >> 24) & 0xFF] << 24) | (inv_sbox[(s0 >> 16) & 0xFF] << 16) | (inv_sbox[(s3 >> 8) & 0xFF] << 8) | inv_sbox[s2 & 0xFF]) ^ rk10[1] ^ p1
        u2 = ((inv_sbox[(s2 >> 24) & 0xFF] << 24) | (inv_sbox[(s1 >> 16) & 0xFF] << 16) | (inv_sbox[(s0 >> 8) & 0xFF] << 8) | inv_sbox[s3 & 0xFF]) ^ rk10[2] ^ p2
        u3 = ((inv_sbox[(s3 >> 24) & 0xFF] << 24) | (inv_sbox[(s2 >> 16) & 0xFF] << 16) | (inv_sbox[(s1 >> 8) & 0xFF] << 8) | inv_sbox[s0 & 0xFF]) ^ rk10[3] ^ p3
        out[offset:offset + 4] = u0.to_bytes(4, "big")
        out[offset + 4:offset + 8] = u1.to_bytes(4, "big")
        out[offset + 8:offset + 12] = u2.to_bytes(4, "big")
        out[offset + 12:offset + 16] = u3.to_bytes(4, "big")
        p0, p1, p2, p3 = c0, c1, c2, c3
    pad = out[-1]
    if pad < 1 or pad > 16 or any(b != pad for b in out[-pad:]):
        raise ValueError("Invalid encrypted price response")
    return bytes(out[:-pad])


def decrypt_payload_stdlib(value):
    try:
        if not isinstance(value, str) or not value:
            raise ValueError()
        digest = hashlib.md5(SEED.encode("utf-8")).hexdigest()
        key = digest[16:].encode("ascii")
        iv = digest[:16].encode("ascii")
        raw = base64.b64decode(value, validate=True)
        plain = _aes128_cbc_decrypt(raw, key, iv)
        return json.loads(plain.decode("utf-8"))
    except Exception as exc:
        raise ValueError("Invalid encrypted price response") from exc


def _numeric_price_stdlib(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    if isinstance(value, str) and not value.strip():
        return None
    try:
        price = float(value)
    except ValueError:
        return None
    if not math.isfinite(price):
        return None
    rounded = round(price + 1e-12, 2)
    if not (math.isfinite(rounded) and rounded > 0):
        return None
    return int(rounded) if rounded.is_integer() else rounded


def _request_page_stdlib(payload):
    parsed = urlparse(SOURCE_URL)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    data_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "origin": origin,
        "referer": SOURCE_URL,
        "user-agent": "Mozilla/5.0",
    }
    for attempt in range(3):
        try:
            req = Request(ENDPOINT, data=data_bytes, headers=headers, method="POST")
            with urlopen(req, timeout=15) as resp:
                if getattr(resp, "status", 200) != 200:
                    raise ValueError("Price request failed")
                body = json.loads(resp.read().decode("utf-8"))
            if not isinstance(body, dict) or body.get("code") != 1:
                raise ValueError("Invalid price response")
            return decrypt_payload_stdlib(body.get("data"))
        except (URLError, OSError, ValueError, json.JSONDecodeError) as exc:
            if attempt == 2:
                raise ValueError("Price request failed after 3 attempts") from exc
        time.sleep(0.25 * (attempt + 1))


def _fetch_category_stdlib(entry, get_page=_request_page_stdlib):
    _, section, classify, classify1 = entry
    base_payload = {
        "page": 1, "limit": 100, "title": "", "classify": classify, "classify1": classify1,
        "filters": {}, "zhuban_jiekou": "", "zhuban_gongdian": "", "cpu_jiekou": "",
        "cpu_gongdian": "", "zhuban_ddr": "", "neicun_daishu": "", "gonghao": 0,
        "zhuban_banxing": "", "zhuban_pinlv": "",
    }
    total = None
    captured = 0
    stopped = 0
    invalid = 0
    seen = set()
    items = []
    page = 1
    while True:
        data = get_page({**base_payload, "page": page})
        if not isinstance(data, dict) or not isinstance(data.get("list"), list):
            raise ValueError("Invalid category response")
        raw_total = data.get("total")
        if isinstance(raw_total, bool):
            raise ValueError("Invalid category response")
        try:
            num_total = int(raw_total)
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid category response") from exc
        if str(raw_total).strip() != str(num_total) and not (isinstance(raw_total, (int, float)) and raw_total == num_total):
            raise ValueError("Invalid category response")
        if num_total <= 0 or num_total > 100000:
            raise ValueError("Invalid category response")
        if total is None:
            total = num_total
        elif num_total != total:
            raise ValueError("Category total changed during fetch")
        page_rows = data["list"]
        if len(page_rows) != min(100, total - captured):
            raise ValueError("Incomplete category page")
        for raw in page_rows:
            if not isinstance(raw, dict):
                raise ValueError("Invalid item identity")
            raw_id = raw.get("id")
            if isinstance(raw_id, bool) or not isinstance(raw_id, (int, str)) or not str(raw_id).strip():
                raise ValueError("Invalid item identity")
            try:
                raw_classify = int(raw.get("classify"))
                raw_classify1 = int(raw.get("classify1") or 0)
            except (TypeError, ValueError) as exc:
                raise ValueError("Invalid item identity") from exc
            if raw_classify != classify or (classify1 and raw_classify1 != classify1):
                raise ValueError("Invalid item identity")
            ident = str(raw_id)
            if ident in seen:
                raise ValueError("Duplicate item identity")
            seen.add(ident)
            captured += 1
            is_stop = raw.get("is_stop")
            if is_stop is not None and is_stop not in (0, "0", False, 1, "1", True):
                raise ValueError("Invalid item availability")
            if is_stop in (1, "1", True):
                stopped += 1
                continue
            name = str(raw.get("title") or "").strip()
            raw_price = None
            for field in ("price", "classify_price", "jd_price", "mall_price"):
                if raw.get(field) is not None:
                    raw_price = raw[field]
                    break
            price = _numeric_price_stdlib(raw_price)
            if not name or price is None:
                invalid += 1
                continue
            raw_gid = raw.get("gid")
            if raw_gid is not None and (isinstance(raw_gid, bool) or not isinstance(raw_gid, (int, str))):
                raise ValueError("Invalid item identity")
            items.append({
                "id": ident,
                "gid": None if raw_gid is None else str(raw_gid),
                "name": name,
                "price_cny": price,
            })
        if page >= max(1, math.ceil(total / 100)):
            break
        page += 1
    if captured != total:
        raise ValueError("Incomplete category capture")
    return {
        "section": section,
        "total": total,
        "captured_count": captured,
        "stopped_count": stopped,
        "invalid_price_count": invalid,
        "items": items,
    }


def fetch_snapshot_stdlib(category_key="all", get_page=_request_page_stdlib):
    key = "memory" if category_key == "mem" else category_key
    selected = CATEGORIES if key == "all" else tuple(e for e in CATEGORIES if e[0] == key)
    if not selected:
        raise ValueError("Unknown category")
    fetched_categories = [_fetch_category_stdlib(entry, get_page=get_page) for entry in selected]
    return {
        "schema_version": 1,
        "fetched_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_url": SOURCE_URL,
        "categories": fetched_categories,
    }


# ---------------------------------------------------------------------------
# Pure-stdlib secondary public quote source (zero-dependency HTML parser)
# ---------------------------------------------------------------------------
def detect_cpu_packaging(name):
    text = unicodedata.normalize("NFKC", str(name or ""))
    has_box = bool(re.search(r"原盒|盒装|中文盒", text))
    has_tray = bool(re.search(r"散片|(?:^|[\s/（(])散(?:$|[\s/）)])", text))
    if has_box and not has_tray:
        return "box"
    if has_tray and not has_box:
        return "tray"
    return "unknown"


def _request_secondary_html(query_value):
    url = f"{SECONDARY_SOURCE_URL}?zd2={quote(str(query_value), safe='')}"
    headers = {
        "accept": "text/html,application/xhtml+xml",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
    }
    for attempt in range(3):
        try:
            req = Request(url, headers=headers, method="GET")
            with urlopen(req, timeout=12) as resp:
                if getattr(resp, "status", 200) != 200:
                    raise ValueError("Secondary price request failed")
                return resp.read().decode("utf-8", errors="replace")
        except (URLError, OSError, ValueError) as exc:
            if attempt == 2:
                raise ValueError("Secondary price request failed after 3 attempts") from exc
        time.sleep(0.25 * (attempt + 1))


def parse_secondary_html(html_text, section):
    dates = ISO_DATE_RE.findall(html_text or "")
    page_date = max(dates) if dates else ""
    items = []
    invalid = 0
    for idx, (raw_name, raw_price) in enumerate(SECONDARY_ITEM_RE.findall(html_text or "")):
        name = html_lib.unescape(raw_name).strip()
        price = _numeric_price_stdlib(raw_price)
        if not name or price is None or CPU_FORBIDDEN_RE.search(name):
            invalid += 1
            continue
        entry = {
            "id": f"sec:{section}:{idx}",
            "name": name,
            "price_cny": price,
        }
        if section == "cpus":
            entry["packaging"] = detect_cpu_packaging(name)
        items.append(entry)
    return {
        "section": section,
        "total": len(items),
        "invalid_price_count": invalid,
        "page_date": page_date,
        "items": items,
    }


def fetch_secondary_snapshot_stdlib(category_key="all", get_html=_request_secondary_html):
    key = "memory" if category_key == "mem" else category_key
    if key == "all":
        selected = list(SECONDARY_CATEGORIES.items())
    elif key in SECONDARY_CATEGORIES:
        selected = [(key, SECONDARY_CATEGORIES[key])]
    elif key in SECTIONS:
        selected = []
    else:
        raise ValueError("Unknown category")
    fetched_categories = []
    for _, (section, query_value) in selected:
        html_text = get_html(query_value)
        parsed = parse_secondary_html(html_text, section)
        if parsed["items"]:
            fetched_categories.append(parsed)
    return {
        "schema_version": 1,
        "source_id": "secondary",
        "source_url": SECONDARY_SOURCE_URL,
        "fetched_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "categories": fetched_categories,
    }


# ---------------------------------------------------------------------------
# Matching, cross-source calibration, cache build & application
# ---------------------------------------------------------------------------
def normalized(value):
    # Keep capacity, punctuation, kit size, colour and every SKU suffix.
    return "".join(unicodedata.normalize("NFKC", str(value)).upper().split())


def names(item):
    model = normalized(item.get("model", ""))
    brand = normalized(item.get("brand", ""))
    return {model, brand + model} - {""}


def _canonical_brand(text):
    up = unicodedata.normalize("NFKC", str(text or "")).upper()
    for token in sorted(_BRAND_CANONICAL, key=len, reverse=True):
        if token in up:
            return _BRAND_CANONICAL[token]
    return ""


def cpu_sku_key(brand, model):
    """Extract an unambiguous desktop CPU SKU key while preserving every model suffix."""
    text = unicodedata.normalize("NFKC", f"{brand or ''} {model or ''}").upper()
    if CPU_FORBIDDEN_RE.search(text):
        return ""
    spaced = re.sub(r"[^A-Z0-9\u4e00-\u9fff]+", " ", text).strip()
    is_amd = bool(re.search(r"\bAMD\b|RYZEN|锐龙|\bR[3579]\b", spaced))
    is_intel = bool(re.search(r"\bINTEL\b|\bINTE\b|英特尔|酷睿|\bULTRA\b|奔腾|\bI[3579]\b|\bU[3579]\b", spaced))
    if is_amd and not is_intel:
        match = re.search(
            r"(?:(?:RYZEN|锐龙)\s*[3579]?|R[3579]|CPU)\s*(\d{4}\s*(?:X\s*3D2|X\s*3D|XT|GT|X|G|F)?)\b",
            spaced,
        )
        if match:
            return f"AMD:{re.sub(r'\s+', '', match.group(1))}"
    if is_intel and not is_amd:
        match = re.search(r"\bI([3579])\s*(\d{5}(?:KS|KF|K|F|T)?)\b", spaced)
        if match:
            return f"INTEL:I{match.group(1)}-{match.group(2)}"
        match = re.search(
            r"(?:\bULTRA\s*(?:U\s*)?[3579]?\s*(?:处理器\s*)?|\bU\s*[3579]\s+)(\d{3}(?:KF|K|F)?)\s*(PLUS)?\b",
            spaced,
        )
        if match:
            suffix = "PLUS" if match.group(2) else ""
            return f"INTEL:U-{match.group(1)}{suffix}"
        match = re.search(r"(?:PENTIUM|奔腾)\s*(G\d{4}[A-Z]?)\b", spaced)
        if match:
            return f"INTEL:{match.group(1)}"
    return ""


def gpu_sku_key(brand, model):
    """Extract an unambiguous AIC GPU composite key preserving chip, VRAM, color, series and SFF."""
    text = unicodedata.normalize("NFKC", f"{brand or ''} {model or ''}").upper()
    if CPU_FORBIDDEN_RE.search(text):
        return ""
    canon_brand = _canonical_brand(brand) or _canonical_brand(text)
    chip_match = _GPU_CHIP_RE.search(text)
    vram_match = _GPU_VRAM_RE.search(text)
    if not canon_brand or not chip_match or not vram_match:
        return ""
    chip = re.sub(r"\s+", "", chip_match.group(1)).upper()
    vram = int(vram_match.group(1))
    color = "W" if _GPU_WHITE_RE.search(text) else "B"
    sff = "SFF" if "SFF" in text else ""
    series = ""
    for code, patterns in _GPU_SERIES_TOKENS:
        if any(p in text for p in patterns):
            series = code
            break
    if not series:
        return ""
    return f"{canon_brand}:{chip}:{vram}G:{color}:{series}:{sff}"


def mb_sku_key(brand, model):
    """Extract an unambiguous motherboard composite key preserving chipset, DDR, WIFI and revision tokens."""
    text = unicodedata.normalize("NFKC", f"{brand or ''} {model or ''}").upper()
    if CPU_FORBIDDEN_RE.search(text):
        return ""
    canon_brand = _canonical_brand(brand) or _canonical_brand(text)
    chip_match = _MB_CHIPSET_RE.search(text)
    if not canon_brand or not chip_match:
        return ""
    chip = chip_match.group(1)
    eng = re.sub(r"[\u4e00-\u9fff]+", " ", text)
    eng = re.sub(r"[^A-Z0-9]+", " ", eng).strip()
    raw_tokens = eng.split()
    tokens = []
    for tok in raw_tokens:
        if tok == canon_brand or tok in _MB_STOP_WORDS:
            continue
        if tok in ("DDR4", "D4"):
            tok = "D4"
        elif tok in ("DDR5", "D5"):
            tok = "D5"
        elif tok in ("WIFI6E", "WIFI6", "WIFI7", "WIFI"):
            tok = "WIFI7" if tok == "WIFI7" else ("WIFI6E" if tok == "WIFI6E" else "WIFI")
        elif tok == "A" and ("ELITE" in raw_tokens or "PRO" in raw_tokens):
            tok = "AORUS"
        if tok not in tokens:
            tokens.append(tok)
    if len(tokens) < 2:
        return ""
    return f"{canon_brand}:{chip}:{'-'.join(sorted(tokens))}"


def ssd_sku_key(brand, model):
    """Extract an unambiguous NVMe/SSD composite key preserving brand, exact series, capacity and heatsink."""
    text = unicodedata.normalize("NFKC", f"{brand or ''} {model or ''}").upper()
    if CPU_FORBIDDEN_RE.search(text):
        return ""
    canon_brand = _canonical_brand(brand) or _canonical_brand(text)
    if not canon_brand:
        return ""
    spaced = re.sub(r"[^A-Z0-9]+", " ", text).strip()
    series = ""
    for code, pat in _SSD_SERIES_PATTERNS:
        if re.search(rf"(?:^|[^A-Z0-9]){pat}(?:$|[^A-Z0-9])", spaced):
            series = code
            break
    if not series:
        return ""
    cap_tb = re.search(r"(?:^|[^A-Z0-9])([1248])\s*TB?(?:$|[^A-Z0-9])", text)
    cap_gb = re.search(r"(?:^|[^A-Z0-9])(500|512|1000|1024|2000|2048|4000|4096)\s*G(?:B)?(?:$|[^A-Z0-9])", text)
    if cap_tb:
        cap = int(cap_tb.group(1)) * 1000
    elif cap_gb:
        val = int(cap_gb.group(1))
        cap = 500 if val in (500, 512) else int(round(val / 1000.0) * 1000)
    else:
        return ""
    heatsink = "HS" if re.search(r"散热片|马甲|HEATSINK", text) else ""
    return f"{canon_brand}:{series}:{cap}G:{heatsink}"


def secondary_spec_group_key(section, name):
    """Return a canonical spec-group key for secondary cross-source median benchmarking."""
    text = unicodedata.normalize("NFKC", str(name or "")).upper()
    if section == "cpus":
        return cpu_sku_key("", text)
    if section == "gpus":
        cm = _GPU_CHIP_RE.search(text)
        vm = _GPU_VRAM_RE.search(text)
        if cm and vm:
            return f"{re.sub(r'\\s+', '', cm.group(1)).upper()}:{int(vm.group(1))}G"
        return ""
    if section == "memory":
        gen = "DDR5" if re.search(r"\b(?:DDR5|D5)\b", text) else ("DDR4" if re.search(r"\b(?:DDR4|D4)\b", text) else "")
        cap_m = re.search(r"(?:^|[^A-Z0-9])(16|24|32|48|64|96|128)\s*G(?:B)?(?:$|[^A-Z0-9])", text)
        freq_m = re.search(r"\b(3200|3600|4800|5200|5600|6000|6400|6800|7200|7600|8000)\b", text)
        if gen and cap_m and freq_m:
            return f"{gen}:{int(cap_m.group(1))}G:{int(freq_m.group(1))}"
        return ""
    if section == "storage":
        gen_m = re.search(r"PCIE\s*([45])(?:\.0)?", text)
        cap_tb = re.search(r"(?:^|[^A-Z0-9])([1248])\s*TB?(?:$|[^A-Z0-9])", text)
        cap_gb = re.search(r"(?:^|[^A-Z0-9])(500|512|1000|1024|2000|2048|4000)\s*G(?:B)?(?:$|[^A-Z0-9])", text)
        cap = int(cap_tb.group(1)) * 1000 if cap_tb else (500 if cap_gb and int(cap_gb.group(1)) in (500, 512) else (int(cap_gb.group(1)) // 1000 * 1000 if cap_gb else 0))
        if gen_m and cap:
            return f"PCIE{gen_m.group(1)}:{cap}G"
        return ""
    if section == "motherboards":
        cm = _MB_CHIPSET_RE.search(text)
        if cm:
            chip = cm.group(1).rstrip("M")
            gen = "DDR4" if re.search(r"\b(?:DDR4|D4)\b", text) else ("DDR5" if re.search(r"\b(?:DDR5|D5)\b", text) else "")
            return f"{chip}:{gen}" if gen else chip
        return ""
    return ""


def compute_secondary_benchmarks(categories):
    """Aggregate secondary live rows into compact per-spec-group median benchmarks."""
    benchmarks = {}
    for category in categories:
        section = category.get("section")
        if section not in ("cpus", "gpus", "memory", "storage", "motherboards"):
            continue
        grouped = defaultdict(list)
        for row in category.get("items", []):
            price = row.get("price_cny")
            if not valid_price(price):
                continue
            key = secondary_spec_group_key(section, row.get("name", ""))
            if key:
                grouped[key].append((float(price), row.get("packaging", "unknown")))
        sec_map = {}
        for key, entries in grouped.items():
            prices = sorted(p for p, _ in entries)
            record = {
                "median_cny": round(median(prices), 2),
                "min_cny": prices[0],
                "max_cny": prices[-1],
                "count": len(prices),
            }
            if category.get("page_date"):
                record["page_date"] = category["page_date"]
            if section == "cpus":
                box_prices = sorted(p for p, pkg in entries if pkg == "box")
                tray_prices = sorted(p for p, pkg in entries if pkg == "tray")
                if box_prices:
                    record["box_median_cny"] = round(median(box_prices), 2)
                if tray_prices:
                    record["tray_median_cny"] = round(median(tray_prices), 2)
                record["preferred_packaging"] = "box" if box_prices else ("tray" if tray_prices else "unknown")
                record["median_cny"] = record.get("box_median_cny", record.get("tray_median_cny", record["median_cny"]))
            sec_map[key] = record
        if sec_map:
            benchmarks[section] = sec_map
    return benchmarks


def classify_calibration(primary_price, secondary_price, packaging="unknown"):
    """Classify spread between primary and secondary quotes for the same exact SKU."""
    p = float(primary_price)
    s = float(secondary_price)
    low = min(p, s)
    if low <= 0:
        return "single_source", 0.0
    spread = round(abs(p - s) / low * 100.0, 1)
    if spread <= DUAL_VERIFIED_MAX_SPREAD_PCT:
        return "dual_verified", spread
    div_threshold = SOURCE_TRAY_DIVERGENCE_THRESHOLD_PCT if packaging == "tray" else SOURCE_DIVERGENCE_THRESHOLD_PCT
    if spread <= div_threshold:
        return "source_spread", spread
    return ("source_divergence_high" if p > s else "source_divergence_low"), spread


def _canonical_cpu_rank(index, item):
    ident = str(item.get("id", ""))
    return (
        1 if ident.startswith("demo-") else 0,
        0 if item.get("integrated_graphics") is not None else 1,
        0 if item.get("power_w") is not None else 1,
        0 if item.get("cores_threads") else 1,
        1 if HASH_ID_SUFFIX_RE.search(ident) else 0,
        index,
    )


def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("quote timestamp must include timezone")
    return dt


def valid_price(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0)


def read_base(data_dir):
    sections = {}
    for stem in CATALOGUE_STEMS:
        doc = load_data_document(data_dir, stem, allow_missing=False)
        sections.update({key: rows for key, rows in doc.items() if key in SECTIONS.values()})
    return sections


def read_base_dates(data_dir):
    dates = {}
    for stem in CATALOGUE_STEMS:
        doc = load_data_document(data_dir, stem, allow_missing=False)
        metadata = doc.get("metadata", {})
        value = metadata.get("price_date", metadata.get("cutoff_date"))
        # Date-only package references start at midnight in the reference market.
        try:
            dt = datetime.fromisoformat(str(value)).replace(tzinfo=timezone(timedelta(hours=8)))
        except (TypeError, ValueError):
            dt = None
        dates.update({key: dt for key in doc if key in SECTIONS.values()})
    return dates


def due_categories(requested, cache, base_dates, now):
    due, retained = [], {}
    for key in requested:
        section = SECTIONS[key]
        group = cache.get("sections", {}).get(section)
        try:
            previous = timestamp(group["fetched_at"]) if group is not None else base_dates.get(section)
        except (KeyError, TypeError, ValueError):
            previous = None
        if previous is None or now < previous or now - previous >= MAX_AGE:
            due.append(key)
        else:
            retained[key] = {"reference_time": previous.isoformat(),
                             "next_refresh_at": (previous + MAX_AGE).isoformat()}
    return due, retained


def build_cache(snapshot, sections, now=None):
    now = now or datetime.now(timezone.utc)
    if snapshot.get("schema_version") != 1 or snapshot.get("source_url") != SOURCE_URL:
        raise ValueError("unsupported price snapshot")
    fetched = timestamp(snapshot["fetched_at"])
    if not timedelta(0) <= now - fetched < MAX_AGE:
        raise ValueError("snapshot is stale or future-dated")
    categories = snapshot.get("categories")
    if not isinstance(categories, list) or not categories:
        raise ValueError("empty price snapshot")
    cache = {"schema_version": 1, "source_url": SOURCE_URL, "sections": {}}
    stats = {}
    for category in categories:
        section = category["section"]
        if section not in SECTIONS.values() or section in cache["sections"]:
            raise ValueError("unknown or duplicate category")
        total = category["total"]
        if isinstance(total, bool) or not isinstance(total, int) or total <= 0:
            raise ValueError("invalid category total")
        if category.get("captured_count") != total:
            raise ValueError("incomplete category snapshot")
        rows = category["items"]
        if not isinstance(rows, list) or len(rows) > total:
            raise ValueError("invalid category rows")
        excluded = [category.get("stopped_count"), category.get("invalid_price_count")]
        if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in excluded):
            raise ValueError("invalid excluded quote counts")
        if len(rows) + sum(excluded) != total:
            raise ValueError("incomplete category quote accounting")
        remote = defaultdict(list)
        seen = set()
        for row in rows:
            rid = row.get("id")
            if rid is None or str(rid) in seen:
                raise ValueError("missing or duplicate product ID")
            seen.add(str(rid))
            if not isinstance(row.get("name"), str) or not normalized(row["name"]):
                raise ValueError("invalid product name")
            if not valid_price(row.get("price_cny")):
                raise ValueError("invalid quote")
            remote[normalized(row["name"])].append(row)
        local = defaultdict(set)
        section_items = sections.get(section, [])
        for item in section_items:
            for name in names(item):
                local[name].add(item["id"])
        quotes = {}
        candidates = {}
        used = defaultdict(list)
        for item in section_items:
            hits = {str(row["id"]): row for name in names(item)
                    if len(local[name]) == 1 and len(remote.get(name, [])) == 1
                    for row in remote[name]}
            if len(hits) == 1:
                row = next(iter(hits.values()))
                candidates[item["id"]] = (item, row)
                used[str(row["id"])].append(item["id"])
        matched_remote_ids = set()
        for item_id, (item, row) in candidates.items():
            if len(used[str(row["id"])]) != 1:
                continue
            quotes[item_id] = {"model": item["model"], "brand": item.get("brand", ""),
                               "price_cny": row["price_cny"], "upstream_id": str(row["id"]),
                               "source_name": row["name"]}
            matched_remote_ids.add(str(row["id"]))

        # For desktop CPUs only, resolve duplicate local catalog rows and verbose
        # remote titles by unambiguous exact CPU SKU key (single remote row -> single
        # canonical local CPU entry sharing one socket).
        if section == "cpus":
            matched_skus = {
                cpu_sku_key(item.get("brand", ""), item.get("model", ""))
                for item in section_items
                if item["id"] in quotes
            } - {""}
            remote_by_sku = defaultdict(list)
            for row in rows:
                sku = cpu_sku_key("", row["name"])
                if sku:
                    remote_by_sku[sku].append(row)
            local_by_sku = defaultdict(list)
            for idx, item in enumerate(section_items):
                sku = cpu_sku_key(item.get("brand", ""), item.get("model", ""))
                if sku:
                    local_by_sku[sku].append((idx, item))
            for sku, remote_rows in remote_by_sku.items():
                if sku in matched_skus or len(remote_rows) != 1:
                    continue
                row = remote_rows[0]
                if str(row["id"]) in matched_remote_ids:
                    continue
                local_matches = local_by_sku.get(sku, [])
                if not local_matches:
                    continue
                sockets = {str(it.get("socket")).upper() for _, it in local_matches if it.get("socket")}
                if len(sockets) > 1:
                    continue
                _, canonical = min(local_matches, key=lambda pair: _canonical_cpu_rank(pair[0], pair[1]))
                if canonical["id"] in quotes:
                    continue
                quotes[canonical["id"]] = {
                    "model": canonical["model"],
                    "brand": canonical.get("brand", ""),
                    "price_cny": row["price_cny"],
                    "upstream_id": str(row["id"]),
                    "source_name": row["name"],
                    "match_mode": "cpu_sku",
                    "cpu_sku": sku,
                }
                matched_remote_ids.add(str(row["id"]))
                matched_skus.add(sku)

        if not quotes:
            raise ValueError(f"no unambiguous product matches in {section}")
        cache["sections"][section] = {"fetched_at": snapshot["fetched_at"], "quotes": quotes}
        stats[section] = {"matched": len(quotes), "unmatched": len(section_items) - len(quotes),
                          "source_count": total}
    return cache, stats


def _pick_secondary_cpu_row(sec_rows):
    """Prefer boxed retail CPU row when available; otherwise fall back to tray/unknown."""
    box = [r for r in sec_rows if r.get("packaging") == "box"]
    if len(box) == 1:
        return box[0]
    if len(box) > 1:
        return None
    tray = [r for r in sec_rows if r.get("packaging") == "tray"]
    if len(tray) == 1:
        return tray[0]
    if len(sec_rows) == 1:
        return sec_rows[0]
    return None


def _index_secondary_rows(section, rows):
    by_name = defaultdict(list)
    by_cpu = defaultdict(list)
    by_gpu = defaultdict(list)
    by_mb = defaultdict(list)
    by_ssd = defaultdict(list)
    for row in rows:
        name = row.get("name", "")
        price = row.get("price_cny")
        if not isinstance(name, str) or not normalized(name) or not valid_price(price):
            continue
        by_name[normalized(name)].append(row)
        if section == "cpus":
            k = cpu_sku_key("", name)
            if k:
                by_cpu[k].append(row)
        elif section == "gpus":
            k = gpu_sku_key("", name)
            if k:
                by_gpu[k].append(row)
        elif section == "motherboards":
            k = mb_sku_key("", name)
            if k:
                by_mb[k].append(row)
        elif section == "storage":
            k = ssd_sku_key("", name)
            if k:
                by_ssd[k].append(row)
    return by_name, by_cpu, by_gpu, by_mb, by_ssd


def merge_secondary_into_cache(cache, secondary_snapshot, sections, now=None, allow_failover_sections=None):
    """Overlay secondary source for exact cross-source calibration, gap-fill, failover and benchmarks."""
    now = now or datetime.now(timezone.utc)
    allow_failover = set(allow_failover_sections or ())
    if (
        not isinstance(secondary_snapshot, dict)
        or secondary_snapshot.get("schema_version") != 1
        or secondary_snapshot.get("source_url") != SECONDARY_SOURCE_URL
    ):
        raise ValueError("unsupported secondary price snapshot")
    sec_fetched = timestamp(secondary_snapshot["fetched_at"])
    if not timedelta(0) <= now - sec_fetched < MAX_AGE:
        raise ValueError("secondary snapshot is stale or future-dated")
    sec_categories = secondary_snapshot.get("categories")
    if not isinstance(sec_categories, list):
        raise ValueError("invalid secondary snapshot categories")

    sec_date_default = sec_fetched.astimezone(timezone(timedelta(hours=8))).date().isoformat()
    benchmarks = compute_secondary_benchmarks(sec_categories)
    existing_benchmarks = cache.get("secondary_benchmarks")
    if not isinstance(existing_benchmarks, dict):
        existing_benchmarks = {}
    existing_benchmarks.update(benchmarks)
    cache["secondary_source_url"] = SECONDARY_SOURCE_URL
    cache["secondary_fetched_at"] = secondary_snapshot["fetched_at"]
    cache["secondary_benchmarks"] = existing_benchmarks

    sec_stats = {}
    for category in sec_categories:
        section = category.get("section")
        if section not in SECTIONS.values():
            continue
        sec_rows = category.get("items") or []
        if not sec_rows:
            continue
        page_date = category.get("page_date") or sec_date_default
        section_items = sections.get(section, [])
        item_by_id = {item["id"]: item for item in section_items}

        by_name, by_cpu, by_gpu, by_mb, by_ssd = _index_secondary_rows(section, sec_rows)
        local_by_name = defaultdict(set)
        local_by_cpu = defaultdict(list)
        local_by_gpu = defaultdict(list)
        local_by_mb = defaultdict(list)
        local_by_ssd = defaultdict(list)
        for idx, item in enumerate(section_items):
            for nm in names(item):
                local_by_name[nm].add(item["id"])
            if section == "cpus":
                k = cpu_sku_key(item.get("brand", ""), item.get("model", ""))
                if k:
                    local_by_cpu[k].append((idx, item))
            elif section == "gpus":
                k = gpu_sku_key(item.get("brand", ""), item.get("model", ""))
                if k:
                    local_by_gpu[k].append(item)
            elif section == "motherboards":
                k = mb_sku_key(item.get("brand", ""), item.get("model", ""))
                if k:
                    local_by_mb[k].append(item)
            elif section == "storage":
                k = ssd_sku_key(item.get("brand", ""), item.get("model", ""))
                if k:
                    local_by_ssd[k].append(item)

        group = cache["sections"].get(section)
        is_failover = group is None and section in allow_failover
        if is_failover:
            group = {
                "fetched_at": secondary_snapshot["fetched_at"],
                "source_mode": "secondary_failover",
                "quotes": {},
            }
        if group is None:
            continue

        quotes = group["quotes"]
        calibrated = 0
        dual_verified = 0
        diverged = 0
        gap_filled = 0

        # Pass A: Cross-calibrate every item already priced by Primary
        for item_id, quote in quotes.items():
            item = item_by_id.get(item_id)
            if not item or quote.get("price_source_tier") == "secondary":
                continue
            sec_row = None
            for nm in names(item):
                if len(local_by_name[nm]) == 1 and len(by_name.get(nm, [])) == 1:
                    sec_row = by_name[nm][0]
                    break
            if sec_row is None and section == "cpus":
                sku = cpu_sku_key(item.get("brand", ""), item.get("model", ""))
                if sku and sku in by_cpu:
                    sec_row = _pick_secondary_cpu_row(by_cpu[sku])
            elif sec_row is None and section == "gpus":
                sku = gpu_sku_key(item.get("brand", ""), item.get("model", ""))
                if sku and len(by_gpu.get(sku, [])) == 1:
                    sec_row = by_gpu[sku][0]
            elif sec_row is None and section == "motherboards":
                sku = mb_sku_key(item.get("brand", ""), item.get("model", ""))
                if sku and len(by_mb.get(sku, [])) == 1:
                    sec_row = by_mb[sku][0]
            elif sec_row is None and section == "storage":
                sku = ssd_sku_key(item.get("brand", ""), item.get("model", ""))
                if sku and len(by_ssd.get(sku, [])) == 1:
                    sec_row = by_ssd[sku][0]
            if sec_row is None:
                continue
            pkg = sec_row.get("packaging", "unknown") if section == "cpus" else "unknown"
            status, spread = classify_calibration(quote["price_cny"], sec_row["price_cny"], packaging=pkg)
            quote["price_sources"] = ["primary", "secondary"]
            quote["secondary_price_cny"] = sec_row["price_cny"]
            quote["secondary_date"] = page_date
            quote["secondary_source_name"] = sec_row["name"]
            quote["calibration_status"] = status
            quote["calibration_spread_percent"] = spread
            if section == "cpus":
                quote["secondary_packaging"] = pkg
            calibrated += 1
            if status == "dual_verified":
                dual_verified += 1
            elif status in ("source_divergence_high", "source_divergence_low"):
                diverged += 1

        # Pass B: Fill strictly unambiguous unmatched SKUs (or populate failover section)
        covered_cpu_skus = set()
        if section == "cpus":
            for qid in quotes:
                it = item_by_id.get(qid)
                if it:
                    sk = cpu_sku_key(it.get("brand", ""), it.get("model", ""))
                    if sk:
                        covered_cpu_skus.add(sk)

        # B1: Strict exact normalized name 1-to-1
        for item in section_items:
            if item["id"] in quotes:
                continue
            hits = {
                str(r["id"]): r
                for nm in names(item)
                if len(local_by_name[nm]) == 1 and len(by_name.get(nm, [])) == 1
                for r in by_name[nm]
            }
            if len(hits) == 1:
                row = next(iter(hits.values()))
                entry = {
                    "model": item["model"],
                    "brand": item.get("brand", ""),
                    "price_cny": row["price_cny"],
                    "upstream_id": str(row["id"]),
                    "source_name": row["name"],
                    "match_mode": "secondary_exact",
                    "price_source_tier": "secondary",
                    "price_sources": ["secondary"],
                    "secondary_date": page_date,
                }
                if section == "cpus":
                    entry["secondary_packaging"] = row.get("packaging", "unknown")
                quotes[item["id"]] = entry
                gap_filled += 1
                if section == "cpus":
                    sk = cpu_sku_key(item.get("brand", ""), item.get("model", ""))
                    if sk:
                        covered_cpu_skus.add(sk)

        # B2: Canonical CPU SKU gap-fill
        if section == "cpus":
            for sku, rows_for_sku in by_cpu.items():
                if sku in covered_cpu_skus:
                    continue
                sec_row = _pick_secondary_cpu_row(rows_for_sku)
                if sec_row is None:
                    continue
                local_matches = local_by_cpu.get(sku, [])
                if not local_matches:
                    continue
                sockets = {str(it.get("socket")).upper() for _, it in local_matches if it.get("socket")}
                if len(sockets) > 1:
                    continue
                _, canonical = min(local_matches, key=lambda pair: _canonical_cpu_rank(pair[0], pair[1]))
                if canonical["id"] in quotes:
                    continue
                quotes[canonical["id"]] = {
                    "model": canonical["model"],
                    "brand": canonical.get("brand", ""),
                    "price_cny": sec_row["price_cny"],
                    "upstream_id": str(sec_row["id"]),
                    "source_name": sec_row["name"],
                    "match_mode": "secondary_cpu_sku",
                    "cpu_sku": sku,
                    "price_source_tier": "secondary",
                    "price_sources": ["secondary"],
                    "secondary_packaging": sec_row.get("packaging", "unknown"),
                    "secondary_date": page_date,
                }
                covered_cpu_skus.add(sku)
                gap_filled += 1

        # B3: Strict 1-to-1 GPU / Motherboard / SSD composite SKU gap-fill
        if section in ("gpus", "motherboards", "storage"):
            sec_map = {"gpus": by_gpu, "motherboards": by_mb, "storage": by_ssd}[section]
            loc_map = {"gpus": local_by_gpu, "motherboards": local_by_mb, "storage": local_by_ssd}[section]
            mode = {"gpus": "secondary_gpu_sku", "motherboards": "secondary_mb_sku", "storage": "secondary_ssd_sku"}[section]
            key_field = {"gpus": "gpu_sku", "motherboards": "mb_sku", "storage": "ssd_sku"}[section]
            for sku, rows_for_sku in sec_map.items():
                if len(rows_for_sku) != 1:
                    continue
                loc_rows = loc_map.get(sku, [])
                if len(loc_rows) != 1:
                    continue
                item = loc_rows[0]
                if item["id"] in quotes:
                    continue
                sec_row = rows_for_sku[0]
                quotes[item["id"]] = {
                    "model": item["model"],
                    "brand": item.get("brand", ""),
                    "price_cny": sec_row["price_cny"],
                    "upstream_id": str(sec_row["id"]),
                    "source_name": sec_row["name"],
                    "match_mode": mode,
                    key_field: sku,
                    "price_source_tier": "secondary",
                    "price_sources": ["secondary"],
                    "secondary_date": page_date,
                }
                gap_filled += 1

        if is_failover and quotes:
            cache["sections"][section] = group
        sec_stats[section] = {
            "secondary_source_count": len(sec_rows),
            "calibrated": calibrated,
            "dual_verified": dual_verified,
            "diverged": diverged,
            "gap_filled": gap_filled,
            "failover": bool(is_failover and quotes),
        }
    return cache, sec_stats


def _verify_cached_quote(section, item, quote):
    if quote["model"] != item["model"] or quote["brand"] != item.get("brand", "") or not valid_price(quote["price_cny"]):
        return False
    mode = quote.get("match_mode")
    if mode in ("cpu_sku", "secondary_cpu_sku"):
        if section != "cpus":
            return False
        item_sku = cpu_sku_key(item.get("brand", ""), item.get("model", ""))
        source_sku = cpu_sku_key("", quote.get("source_name", ""))
        return bool(item_sku and item_sku == source_sku and item_sku == quote.get("cpu_sku"))
    if mode == "secondary_gpu_sku":
        if section != "gpus":
            return False
        item_sku = gpu_sku_key(item.get("brand", ""), item.get("model", ""))
        source_sku = gpu_sku_key("", quote.get("source_name", ""))
        return bool(item_sku and item_sku == source_sku and item_sku == quote.get("gpu_sku"))
    if mode == "secondary_mb_sku":
        if section != "motherboards":
            return False
        item_sku = mb_sku_key(item.get("brand", ""), item.get("model", ""))
        source_sku = mb_sku_key("", quote.get("source_name", ""))
        return bool(item_sku and item_sku == source_sku and item_sku == quote.get("mb_sku"))
    if mode == "secondary_ssd_sku":
        if section != "storage":
            return False
        item_sku = ssd_sku_key(item.get("brand", ""), item.get("model", ""))
        source_sku = ssd_sku_key("", quote.get("source_name", ""))
        return bool(item_sku and item_sku == source_sku and item_sku == quote.get("ssd_sku"))
    return normalized(quote["source_name"]) in names(item)


_CALIBRATION_ITEM_FIELDS = (
    "calibration_status", "calibration_spread_percent", "secondary_price_cny",
    "secondary_date", "secondary_packaging", "price_sources", "price_source_tier",
    "price_packaging",
)


def apply_cached_prices(sections, data_dir, now=None):
    path = Path(data_dir) / CACHE_NAME
    if not path.exists():
        return sections  # Dated offline references remain usable only as such.
    now = now or datetime.now(timezone.utc)
    try:
        cache = json.loads(path.read_text(encoding="utf-8"))
        if cache.get("schema_version") != 1 or cache.get("source_url") != SOURCE_URL:
            raise ValueError("unsupported quote cache")
        for section, group in cache["sections"].items():
            if section not in SECTIONS.values():
                raise ValueError("unknown quote category")
            fetched = timestamp(group["fetched_at"])
            age = now - fetched
            fresh = timedelta(0) <= age < MAX_AGE
            quote_date = fetched.astimezone(timezone(timedelta(hours=8))).date().isoformat()
            for item in sections.get(section, []):
                # No stale or unmatched quote silently falls back to the shipped price.
                item["price_cny"] = None
                item["price_status"] = "needs_market_quote"
                item.pop("price_date", None)
                for field in _CALIBRATION_ITEM_FIELDS:
                    item.pop(field, None)
                quote = group["quotes"].get(item["id"]) if fresh else None
                if not quote or not _verify_cached_quote(section, item, quote):
                    continue
                effective_date = quote.get("secondary_date") if quote.get("price_source_tier") == "secondary" else quote_date
                item.update(
                    price_cny=quote["price_cny"],
                    price_date=effective_date or quote_date,
                    price_status="channel_quote",
                )
                for field in ("calibration_status", "calibration_spread_percent", "secondary_price_cny",
                              "secondary_date", "secondary_packaging", "price_sources", "price_source_tier"):
                    if field in quote:
                        item[field] = quote[field]
                if quote.get("price_source_tier") == "secondary":
                    if quote.get("secondary_packaging") == "tray":
                        item["price_packaging"] = "tray"
                        existing_note = str(item.get("price_note") or "").strip()
                        tag = "第二源散片渠道参考价"
                        if tag not in existing_note:
                            item["price_note"] = f"{existing_note}；{tag}" if existing_note else tag
                    elif quote.get("secondary_packaging") == "box":
                        item["price_packaging"] = "box"
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise ValueError("price cache is invalid; rerun refresh_prices.py") from exc
    return sections


def load_secondary_benchmarks(data_dir, now=None):
    """Return fresh secondary spec-group median benchmarks from live_prices.json if present."""
    path = Path(data_dir) / CACHE_NAME
    if not path.exists():
        return {}
    now = now or datetime.now(timezone.utc)
    try:
        cache = json.loads(path.read_text(encoding="utf-8"))
        benchmarks = cache.get("secondary_benchmarks")
        sec_fetched = cache.get("secondary_fetched_at")
        if not isinstance(benchmarks, dict) or not sec_fetched:
            return {}
        fetched = timestamp(sec_fetched)
        if not timedelta(0) <= now - fetched < MAX_AGE:
            return {}
        return benchmarks
    except (OSError, ValueError, TypeError, KeyError):
        return {}


def atomic_write(path, document):
    path = Path(path)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(document, handle, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _fetch_batch(key, engine="auto"):
    """Fetch primary public quotes directly via pure Python 3 stdlib HTTPS."""
    if engine not in ("auto", "python"):
        raise ValueError("unsupported fetch engine")
    return fetch_snapshot_stdlib(key)


def _fetch_secondary_batch(key):
    return fetch_secondary_snapshot_stdlib(key)


def main():
    parser = argparse.ArgumentParser(description="检查报价时间；满 3 天才获取公开渠道报价并双源校准，不改硬件规格或底价。")
    parser.add_argument("--category", choices=["all", *SECTIONS], default="all")
    parser.add_argument("--dry-run", action="store_true", help="抓取并校验，显示匹配数量，不写缓存")
    parser.add_argument("--engine", choices=["auto", "python"], default="auto",
                        help="主源抓取引擎：全程使用纯 Python 3 标准库，无第三方依赖或外部子进程")
    parser.add_argument("--sources", choices=["both", "primary", "secondary"], default="both",
                        help="报价源模式：默认 both（主源 + 第二源交叉校准与故障容灾），也可指定 primary 或 secondary")
    args = parser.parse_args()
    try:
        path = ROOT / "data" / CACHE_NAME
        cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
            "schema_version": 1, "source_url": SOURCE_URL, "sections": {}}
        if cache.get("schema_version") != 1 or cache.get("source_url") != SOURCE_URL or not isinstance(cache.get("sections"), dict):
            raise ValueError("invalid old cache")
        requested = list(SECTIONS) if args.category == "all" else [args.category]
        due, retained = due_categories(requested, cache, read_base_dates(ROOT / "data"), datetime.now(timezone.utc))
        if not due:
            print(json.dumps({"ok": True, "skipped": True, "network_requested": False,
                              "reason": "报价未满 3 天，直接使用已有数据。", "retained": retained}, ensure_ascii=False))
            return 0
        sections = read_base(ROOT / "data")
        stats = {}
        secondary_stats = {}
        secondary_status = "disabled" if args.sources == "primary" else "ok"
        primary_failed_batches = []
        # When only some categories are due, request those only.
        batches = ["all"] if len(due) == len(SECTIONS) else due
        for key in batches:
            expected = set(SECTIONS.values()) if key == "all" else {SECTIONS[key]}
            if args.sources == "secondary":
                sec_snapshot = _fetch_secondary_batch(key)
                _, s_counts = merge_secondary_into_cache(
                    cache, sec_snapshot, sections, allow_failover_sections=expected,
                )
                if not any(v.get("failover") or v.get("gap_filled") for v in s_counts.values()):
                    raise ValueError("secondary price fetch produced no unambiguous matches")
                secondary_stats.update(s_counts)
                continue

            primary_ok = False
            try:
                snapshot = _fetch_batch(key, engine=args.engine)
                updated, counts = build_cache(snapshot, sections)
                if set(updated["sections"]) != expected:
                    raise ValueError("missing requested categories")
                cache["sections"].update(updated["sections"])
                stats.update(counts)
                primary_ok = True
            except Exception:
                if args.sources != "both":
                    raise
                primary_failed_batches.append(key)

            if args.sources == "both":
                if primary_ok:
                    try:
                        sec_snapshot = _fetch_secondary_batch(key)
                        _, s_counts = merge_secondary_into_cache(cache, sec_snapshot, sections)
                        secondary_stats.update(s_counts)
                    except Exception:
                        secondary_status = "unavailable"
                else:
                    sec_snapshot = _fetch_secondary_batch(key)
                    _, s_counts = merge_secondary_into_cache(
                        cache, sec_snapshot, sections, allow_failover_sections=expected,
                    )
                    if not any(v.get("failover") for v in s_counts.values()):
                        raise ValueError("primary and secondary price fetch both failed; existing cache unchanged")
                    secondary_stats.update(s_counts)

        if not args.dry_run:
            atomic_write(path, cache)
        payload = {
            "ok": True,
            "dry_run": args.dry_run,
            "sources": args.sources,
            "retained": retained,
            "categories": stats,
            "source_url": SOURCE_URL,
            "note": "仅为本次公开渠道报价，不是支付实价；未匹配项不冒用旧价。",
        }
        if args.sources != "primary":
            payload["secondary_source_url"] = SECONDARY_SOURCE_URL
            payload["secondary_status"] = secondary_status
            payload["secondary_categories"] = secondary_stats
        if primary_failed_batches:
            payload["primary_failed_batches"] = primary_failed_batches
            payload["failover_active"] = True
        print(json.dumps(payload, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc), "cache_unchanged": True}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
