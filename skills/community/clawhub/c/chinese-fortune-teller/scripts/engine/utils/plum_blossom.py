# server/utils/plum_blossom.py
from datetime import datetime
import sxtwl

TRIGRAMS = {1: "乾 (Qian/Metal)", 2: "兌 (Dui/Metal)", 3: "離 (Li/Fire)", 4: "震 (Zhen/Wood)", 
            5: "巽 (Xun/Wood)", 6: "坎 (Kan/Water)", 7: "艮 (Gen/Earth)", 8: "坤 (Kun/Earth)"}

def get_hour_branch_index(hour: int) -> int:
    """Returns 1-12 for Zi to Hai"""
    return ((hour + 1) // 2) % 12 + 1

def calculate_hexagrams(dt: datetime) -> dict:
    # Use sxtwl for accurate lunar date and year branch conversions
    day_info = sxtwl.fromSolar(dt.year, dt.month, dt.day)
    y = day_info.getYearGZ().dz + 1  # Branch index (1 for Zi, 2 for Chou, ..., 12 for Hai)
    m = day_info.getLunarMonth()
    d = day_info.getLunarDay()
    h = get_hour_branch_index(dt.hour)
    
    upper_idx = (y + m + d) % 8 or 8
    lower_idx = (y + m + d + h) % 8 or 8
    moving_yao = (y + m + d + h) % 6 or 6
    
    # Calculate Changed Hexagram (變卦)
    changed_upper_idx = upper_idx
    changed_lower_idx = lower_idx
    if moving_yao <= 3:
        changed_lower_idx = (lower_idx + 4) % 8 or 8 # Flip opposite trigram roughly
    else:
        changed_upper_idx = (upper_idx + 4) % 8 or 8
        
    return {
        "base_hexagram": f"上{TRIGRAMS[upper_idx]} 下{TRIGRAMS[lower_idx]}",
        "changed_hexagram": f"上{TRIGRAMS[changed_upper_idx]} 下{TRIGRAMS[changed_lower_idx]}",
        "moving_yao": moving_yao
    }
