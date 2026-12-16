import datetime


def _get_year_gz(year: int) -> str:
    """Get the Heavenly Stem and Earthly Branch (Ganzhi) for a given year."""
    gan = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
    zhi = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
    # Year 4 was Jia Zi (0, 0)
    idx = (year - 4) % 60
    return gan[idx % 10] + zhi[idx % 12]


ZODIAC_BY_BRANCH_ZH = {
    "子": "鼠", "丑": "牛", "寅": "虎", "卯": "兔", "辰": "龍", "巳": "蛇",
    "午": "馬", "未": "羊", "申": "猴", "酉": "雞", "戌": "狗", "亥": "豬",
}


ZODIAC_BY_BRANCH_EN = {
    "子": "Rat", "丑": "Ox", "寅": "Tiger", "卯": "Rabbit", "辰": "Dragon", "巳": "Snake",
    "午": "Horse", "未": "Goat", "申": "Monkey", "酉": "Rooster", "戌": "Dog", "亥": "Pig",
}


def _zodiac_for_branch(branch: str, is_zh: bool) -> str:
    """Map a birth-year Earthly Branch to its zodiac animal, so the LLM is
    given the fact directly instead of deriving it (and sometimes getting it
    wrong) from the Bazi string on its own."""
    table = ZODIAC_BY_BRANCH_ZH if is_zh else ZODIAC_BY_BRANCH_EN
    return table.get(branch, "未知" if is_zh else "Unknown")


def _generate_luck_cycle_mapping(birth_year: int, birth_branch: str, start_age: float, is_zh: bool) -> str:
    """Generate a structured mapping of 10-year luck cycles and key years."""
    six_harmonies = {
        "子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
        "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"
    }
    # Simple punishment mapping relative to birth branch
    # Note: Traditional punishment logic can be complex, this focuses on direct relations
    direct_punishments = {
        "子": "卯", "卯": "子",
        "寅": ("巳", "申"), "巳": ("申", "寅"), "申": ("寅", "巳"),
        "丑": ("戌", "未"), "戌": ("未", "丑"), "未": ("丑", "戌"),
        "辰": "辰", "午": "午", "酉": "酉", "亥": "亥"
    }

    crash_punishments = {
        "子": "午", "午": "子",
        "卯": "酉", "酉": "卯",
        "寅": "申", "申": "寅",
        "巳": "亥", "亥": "巳",
        "丑": "未", "未": "丑",
        "辰": "戌", "戌": "辰"
    }

    break_punishments = {
        "子": "酉",
        "酉": "子",
        "卯": "午",
        "午": "卯",
        "辰": "丑",
        "丑": "辰",
        "巳": "申",
        "申": "巳",
        "未": "戌",
        "戌": "未",
        "亥": "寅",
        "寅": "亥"
    }

    harm_punishments = {
        "子": "未",
        "未": "子",
        "丑": "午",
        "午": "丑",
        "寅": "巳",
        "巳": "寅",
        "卯": "辰",
        "辰": "卯",
        "申": "亥",
        "亥": "申",
        "酉": "戌",
        "戌": "酉"
    }

    # 三合局（五行合局）
    sanhe = [
        ["申", "子", "辰"],  # 合水
        ["亥", "卯", "未"],  # 合木
        ["寅", "午", "戌"],  # 合火
        ["巳", "酉", "丑"],  # 合金
    ]

    # 三會局（方位會局）
    sanhui = [
        ["寅", "卯", "辰"],  # 會東方木
        ["巳", "午", "未"],  # 會南方火
        ["申", "酉", "戌"],  # 會西方金
        ["亥", "子", "丑"],  # 會北方水
    ]

    start_cycle_age = int(round(start_age))
    if start_cycle_age == 0:
        start_cycle_age = 1
        
    lines = []
    
    # Major Luck Cycles (10 cycles up to age 100+)
    curr_age = start_cycle_age
    lines.append(f"胎運 {0}-{curr_age}歲 ({birth_year}-{birth_year+curr_age}年)，以命宮為胎運預測") if is_zh else lines.append(f"Birth Cycle {0}-{curr_age} years ({birth_year}-{birth_year+curr_age}), based on 命宮 for prediction")
    for i in range(11): # Up to 110 years
        age_end = curr_age + 9
        year_start = birth_year + curr_age
        year_end = birth_year + age_end
        
        header = f"大運 {curr_age}-{age_end}歲 ({year_start}-{year_end}年)：" if is_zh else f"Major Cycle {curr_age}-{age_end} ({year_start}-{year_end}):"
        lines.append(header)
        
        has_key_year = False
        for year in range(year_start, year_end + 1):
            gz = _get_year_gz(year)
            branch = gz[1]
            relations = []
            
            if branch == birth_branch:
                relations.append("犯太歲 (與本命年支伏吟)" if is_zh else "Value Tai Sui (Same as Birth Year)")
            if branch == crash_punishments.get(birth_branch):
                relations.append(f"六沖 ({birth_branch}{branch}沖)" if is_zh else f"Six Clashes ({birth_branch}-{branch})")
            if branch == six_harmonies.get(birth_branch):
                relations.append(f"六合 ({birth_branch}{branch}合)" if is_zh else f"Six Harmony ({birth_branch}-{branch})")
            if branch == break_punishments.get(birth_branch):
                relations.append(f"六破 ({birth_branch}{branch}破)" if is_zh else f"Six Breaks ({birth_branch}-{branch})")
            if branch == harm_punishments.get(birth_branch):
                relations.append(f"六害 ({birth_branch}{branch}害)" if is_zh else f"Six Harms ({birth_branch}-{branch})")
                
            # Sanhe (三合) check
            if branch != birth_branch:
                for group in sanhe:
                    if branch in group and birth_branch in group:
                        # Extract the third branch for clarity (optional, but good for context)
                        others = [b for b in group if b not in (branch, birth_branch)]
                        relations.append(f"三合/半合 ({birth_branch}{branch}合)" if is_zh else f"San He Harmony ({birth_branch}-{branch})")
                        break
            
            # Sanhui (三會) check
            if branch != birth_branch:
                for group in sanhui:
                    if branch in group and birth_branch in group:
                        relations.append(f"三會 ({birth_branch}{branch}會)" if is_zh else f"San Hui Harmony ({birth_branch}-{branch})")
                        break
            
            # Punishment check
            p = direct_punishments.get(branch)
            if p:
                if isinstance(p, tuple):
                    if birth_branch in p:
                        relations.append("擊刑 (三刑)" if is_zh else "Punishment (Triple)")
                elif p == birth_branch:
                    if branch == birth_branch:
                        relations.append("擊刑 (自刑)" if is_zh else "Punishment (Self)")
                    else:
                        relations.append(f"擊刑 ({branch}{birth_branch}刑)" if is_zh else f"Punishment ({branch}-{birth_branch})")
            
            if relations:
                relation_str = "，".join(relations) if is_zh else ", ".join(relations)
                lines.append(f"- {year}年 ({gz}年)：{relation_str}")
                has_key_year = True
        
        if not has_key_year:
            lines.append("- 此階段無重大刑沖" if is_zh else "- No major clashes in this period")
            
        lines.append("") # Empty line between cycles
        curr_age += 10
        if curr_age > 100:
            break
            
    return "\n".join(lines)


def _format_pan_for_detailed_analysis(pan_data: dict) -> str:
    """Format pan for the specific life analysis prompt template."""
    palace_map = {
        "坎": "宮1（坎宮）",
        "坤": "宮2（坤宮）",
        "震": "宮3（震宮）",
        "巽": "宮4（巽宮）",
        "中": "宮5（中宮）",
        "乾": "宮6（乾宮）",
        "兌": "宮7（兌宮）",
        "艮": "宮8（艮宮）",
        "離": "宮9（離宮）",
    }
    
    # Standard order for the prompt
    order = ["坎", "坤", "震", "巽", "中", "乾", "兌", "艮", "離"]
    
    lines = []
    for p in order:
        label = palace_map.get(p, p)
        sky = pan_data.get("天盤", {}).get(p, "")
        star = pan_data.get("星", {}).get(p, "")
        door = pan_data.get("門", {}).get(p, "")
        god = pan_data.get("神", {}).get(p, "")
        earth = pan_data.get("地盤", {}).get(p, "")
        dark_heaven = pan_data.get("暗干", {}).get(p, "")
        additional_heaven = pan_data.get("寄宮天盤", {}).get(p, "")
        additional_earth = pan_data.get("寄宮地盤", {}).get(p, "")
        patterns = pan_data.get("格局", {}).get(p, [])
        life_cycle_heaven = pan_data.get("長生運", {}).get("天盤", {}).get(p, "")
        life_cycle_additional_heaven = pan_data.get("長生運", {}).get("寄宮天盤", {}).get(p, "")
        life_cycle_earth = pan_data.get("長生運", {}).get("地盤", {}).get(p, "")
        life_cycle_additional_earth = pan_data.get("長生運", {}).get("寄宮地盤", {}).get(p, "")
        
        # Add special markers if present
        extra = []
        
        zf = pan_data.get("值符值使", {})
        if zf.get("值符星宮", [None, None])[1] == p:
            extra.append("值符")
        if zf.get("值使門宮", [None, None])[1] == p:
            extra.append("值使")
            
        all_patterns = extra + patterns
        pattern_str = "/".join(all_patterns) if all_patterns else ""
        
        line = f"{label}：天盤干〔{sky}〕、九星〔{star}〕、八門〔{door}〕、八神〔{god}〕、地盤干〔{earth}〕、寄宮天盤干〔{additional_heaven}〕、寄宮地盤干〔{additional_earth}〕、暗干〔{dark_heaven}〕、十二長生天盤干〔{life_cycle_heaven}〕、十二長生地盤干〔{life_cycle_earth}〕、寄宮十二長生天盤干〔{life_cycle_additional_heaven}〕、寄宮十二長生地盤干〔{life_cycle_additional_earth}〕、格局註記〔{pattern_str}〕"
        lines.append(line)
        
    # add 旬空, 馬星
    xunkong = pan_data.get("旬空", {}).get("時空", "")
    if xunkong:
        lines.append(f"時空亡: {xunkong}")

    horse = pan_data.get("馬星", {}).get("驛馬", "")
    if horse:
        lines.append(f"驛馬: {horse}")
        
    # add genearl patterns
    general_patterns = pan_data.get("整體格局", [])
    if general_patterns:
        lines.append(f"整體格局：{'/'.join(general_patterns)}")
    
    return "\n".join(lines)
