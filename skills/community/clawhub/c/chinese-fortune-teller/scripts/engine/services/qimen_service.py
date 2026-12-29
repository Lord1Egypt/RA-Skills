import logging
from datetime import datetime
from services.calender_service import get_lunar_date_detail
from utils.mapping import (
    earth_number_mapping, solar_term_mapping, six_jia_mapping,
    innate_number_mapping, innate_number_yin_mapping, horse_hour_mapping,
    empty_space_mapping, qimen_grid_mapping, earth_branch_qimen_mapping,
    heaven_to_twelve_life_cycle_mapping, god_to_attribute_mapping,
    star_to_attribute_mapping, door_to_attribute_mapping,
    earth_branch_to_attribute_mapping, question_mapping
)
from utils.constant import (
    EARTH_ROUNDS_HEAVEN, GRIDS_NUMBER_YIN, GRIDS_NUMBER_YANG, GOD, STAR, DOOR,
    HEAVEN, EARTH, TWELVE_LIFE_CYCLE_MAPPING, HEAVEN_YIN, THREE_GENERAL
)
from utils.pattern import (
    tiger_attack_in_grid_solution, heaven_in_tomb_solution, six_slaughter_solution,
    door_attack_solution, star_still_pattern, star_reverse_pattern,
    door_still_pattern, door_reverse_pattern, seven_kill_time,
    seven_kill_time_message, lucky_time, lucky_time_message,
    star_still_pattern_message, star_reverse_pattern_message,
    all_still_pattern_message, door_still_pattern_message,
    all_reverse_pattern_message, door_reverse_pattern_message,
    heaven_escape, heaven_escape_message, earth_escape, earth_escape_message,
    human_escape, human_escape_message, bird_fall, bird_fall_message,
    dragon_back, dragon_back_message, three_warrior_get_door,
    three_warrior_get_door_message, lady_guard_door, lady_guard_door_message,
    snake_attack, snake_attack_message, rooster_dive, rooster_dive_message,
    tiger_attack, tiger_attack_message, dragon_escape, dragon_escape_message,
    sky_net_four_bad, sky_net_four_bad_message, sky_net_four_good,
    sky_net_four_good_message, heaven_in_tomb, heaven_in_tomb_message,
    tiger_attack_in_grid, tiger_attack_in_grid_message, door_attack,
    door_attack_message, six_slaughter, six_slaughter_message, geng_ge,
    geng_ge_message, guai_ge, guai_ge_message
)

logger = logging.getLogger(__name__)

# Constants
QIMEN_CENTER_GRID = 5
QIMEN_REPLACEMENT_GRID = 2
MAX_GRID_NUMBER = 9
SOLAR_TERM_YIN_THRESHOLD = 12





async def get_qimen(date: datetime, require_lunar_date_detail: bool = True):
    try:
        lunar_date_detail = await get_lunar_date_detail(date)
        # print(f"lunar_date_detail: {lunar_date_detail}")

        calendar = lunar_date_detail.get("日期")
        trad_calendar = lunar_date_detail.get("農曆數字")
        bazi = lunar_date_detail.get("八字")
        coming_solar_term = lunar_date_detail.get("下一節氣")

        qimeng_rounds = await get_qimeng_rounds(trad_calendar, bazi, calendar)
        is_yin = await get_is_yin(coming_solar_term)
        qimeng_earth_dict, innate_qimeng_earth_dict = await get_qimeng_earth_dict(qimeng_rounds, is_yin)

        bazi_parts = bazi.split(" ")
        bazi_hour = bazi_parts[3]

        (qimeng_heaven_dict, start_number, six_jia_head, reorder_head) = await get_qimeng_heaven_dict(
            qimeng_earth_dict, innate_qimeng_earth_dict, bazi_hour, is_yin
        )

        qimeng_god_dict = await get_qimeng_god_dict(start_number, is_yin)
        six_jia_head_position = qimeng_earth_dict.get(reorder_head)
        innate_position = innate_number_mapping.get(six_jia_head_position)
        qimeng_star_dict, head_star = await get_qimeng_star_dict(innate_position, qimeng_god_dict, is_yin)

        six_jia_head_position = qimeng_earth_dict.get(six_jia_head)
        qimeng_door_dict, head_door = await get_qimeng_door_dict(
            six_jia_head_position, innate_position, bazi_hour, is_yin, qimeng_heaven_dict
        )

        bazi_hour_heaven = bazi_hour[0] if bazi_hour else ""
        if bazi_hour_heaven == six_jia_head:
            bazi_hour_heaven = reorder_head
        elif bazi_hour_heaven == "甲":
            bazi_hour_heaven = six_jia_head

        (qimeng_dark_heaven_dict, tian_rui_dict, dark_tian_rui_dict) = await get_qimeng_dark_heaven_dict(
            qimeng_heaven_dict, qimeng_star_dict, qimeng_door_dict, bazi_hour_heaven, is_yin
        )

        hour_horse = await get_horse_hour(bazi_hour)
        empty_space = await get_empty_space(six_jia_head)
        
        # Deep copy to prevent state leaking between runs
        import copy
        qimen_grid_data = copy.deepcopy(qimen_grid_mapping)

        for k, v in qimeng_heaven_dict.items():
            if v == 5: continue
            qimen_grid_data[v]["grid_data"]["heaven"] = k

        for k, v in qimeng_earth_dict.items():
            if v == 5:
                qimen_grid_data[2]["grid_data"]["additional_earth"] = k
                continue
            qimen_grid_data[v]["grid_data"]["earth"] = k

        for k, v in qimeng_god_dict.items():
            qimen_grid_data[v]["grid_data"]["god"] = k
            qimen_grid_data[v]["god_attribute"] = god_to_attribute_mapping.get(k)

        for k, v in qimeng_star_dict.items():
            qimen_grid_data[v]["grid_data"]["star"] = k
            qimen_grid_data[v]["star_attribute"] = star_to_attribute_mapping.get(k)

        for k, v in qimeng_door_dict.items():
            qimen_grid_data[v]["grid_data"]["door"] = k
            qimen_grid_data[v]["door_attribute"] = door_to_attribute_mapping.get(k)

        for k, v in qimeng_dark_heaven_dict.items():
            qimen_grid_data[v]["grid_data"]["dark_heaven"] = k

        for i in range(1, 10):
            if i != 5:
                qimen_grid_data[i]["grid_data"]["additional_heaven"] = None

        for k, v in tian_rui_dict.items():
            qimen_grid_data[v]["grid_data"]["additional_heaven"] = k

        for k, v in dark_tian_rui_dict.items():
            if k != qimen_grid_data[v]["grid_data"]["dark_heaven"]:
                qimen_grid_data[v]["grid_data"]["additional_dark_heaven"] = k

        for k, v in earth_branch_qimen_mapping.items():
            if hour_horse in v:
                qimen_grid_data[k]["grid_data"]["has_horse"] = True

            for e in empty_space:
                if e in v:
                    qimen_grid_data[k]["grid_data"]["has_empty_space"] = True
                    break

            qimen_grid_data[k]["earth_branch"] = v

            heaven = qimen_grid_data[k]["grid_data"]["heaven"]
            god = qimen_grid_data[k]["grid_data"]["god"]
            additional_heaven = qimen_grid_data[k]["grid_data"]["additional_heaven"]

            heaven_list = [heaven]
            if god == "值符": heaven_list.append("甲")
            if additional_heaven: heaven_list.append(additional_heaven)

            qimen_grid_data[k]["twelve_life_cycle"] = []
            for h in heaven_list:
                twelve_life_cycle_dict = await get_twelve_life_cycle(h)
                for branch in v:
                    life_cycle = twelve_life_cycle_dict.get(branch)
                    if life_cycle and {h: life_cycle} not in qimen_grid_data[k]["twelve_life_cycle"]:
                        qimen_grid_data[k]["twelve_life_cycle"].append({h: life_cycle})

            earth = qimen_grid_data[k]["grid_data"]["earth"]
            additional_earth = qimen_grid_data[k]["grid_data"]["additional_earth"]
            earth_list = [earth]
            if additional_earth: earth_list.append(additional_earth)

            qimen_grid_data[k]["coming_twelve_life_cycle"] = []
            for e in earth_list:
                twelve_life_cycle_dict = await get_twelve_life_cycle(e)
                for branch in v:
                    life_cycle = twelve_life_cycle_dict.get(branch)
                    if life_cycle and {e: life_cycle} not in qimen_grid_data[k]["coming_twelve_life_cycle"]:
                        qimen_grid_data[k]["coming_twelve_life_cycle"].append({e: life_cycle})

        bazi_month_part = bazi_parts[1] if len(bazi_parts) > 1 else ""
        bazi_month = bazi_month_part[1] if len(bazi_month_part) > 1 else ""
        bazi_month_attribute = earth_branch_to_attribute_mapping.get(bazi_month)

        for k, v in qimen_grid_data.items():
            v["month_attribute"] = bazi_month_attribute

            v["door_attribute_status"] = {
                "month_to_door": get_attribute_status(v["month_attribute"], v["door_attribute"]),
                "grid_to_door": get_attribute_status(v["grid_attribute"], v["door_attribute"]),
                "month_to_grid": get_attribute_status(v["month_attribute"], v["grid_attribute"]),
            }

            v["star_attribute_status"] = {
                "star_to_month": get_attribute_status(v["star_attribute"], v["month_attribute"]),
                "star_to_grid": get_attribute_status(v["star_attribute"], v["grid_attribute"]),
                "star_to_door": get_attribute_status(v["star_attribute"], v["door_attribute"]),
            }
            v["head_door"] = head_door
            v["head_star"] = head_star

        general_pattern, qimen_grid_data = await get_pattern(qimen_grid_data, bazi)

        return {
            "bazi": bazi,
            "general_pattern": general_pattern,
            "qimen_grid_data": qimen_grid_data,
            "qimeng_rounds": qimeng_rounds,
            "is_yin": is_yin,
            "innate_qimeng_earth_dict": innate_qimeng_earth_dict,
            "qimeng_earth_dict": qimeng_earth_dict,
            "qimeng_heaven_dict": qimeng_heaven_dict,
            "qimeng_god_dict": qimeng_god_dict,
            "qimeng_star_dict": qimeng_star_dict,
            "qimeng_door_dict": qimeng_door_dict,
            "qimeng_dark_heaven_dict": qimeng_dark_heaven_dict,
            "tian_rui_dict": tian_rui_dict,
            "dark_tian_rui_dict": dark_tian_rui_dict,
            "hour_horse": hour_horse,
            "empty_space": empty_space,
            "head_door": head_door,
            "head_star": head_star,
            "six_jia_head": six_jia_head,
            "lunar_date_detail": lunar_date_detail if require_lunar_date_detail else None,
        }
    except Exception as e:
        logger.error(f"Error in get_qimen function: {str(e)}")
        raise


async def get_pattern(qimen_grid_data: dict, bazi: str):
    general_pattern = []
    bazi_parts = bazi.split(" ")
    bazi_day_heaven = bazi_parts[2][0]
    bazi_month_heaven = bazi_parts[1][0]
    bazi_year_heaven = bazi_parts[0][0]
    bazi_hour_heaven = bazi_parts[3][0]

    if bazi_parts[3][0] == seven_kill_time.get(bazi_day_heaven):
        general_pattern.append(seven_kill_time_message)

    if bazi_parts[3] == lucky_time.get(bazi_day_heaven):
        general_pattern.append(lucky_time_message)

    stars = [v.get("grid_data").get("star") for k, v in qimen_grid_data.items() if k!=5]
    doors = [v.get("grid_data").get("door") for k, v in qimen_grid_data.items() if k!=5]
    
    is_star_still = stars == star_still_pattern
    is_door_still = doors == door_still_pattern
    is_star_reverse = stars == star_reverse_pattern
    is_door_reverse = doors == door_reverse_pattern

    if is_star_still and is_door_still:
        general_pattern.append(all_still_pattern_message)
    elif is_star_still:
        general_pattern.append(star_still_pattern_message)
    elif is_door_still:
        general_pattern.append(door_still_pattern_message)

    if is_star_reverse and is_door_reverse:
        general_pattern.append(all_reverse_pattern_message)
    elif is_star_reverse:
        general_pattern.append(star_reverse_pattern_message)
    elif is_door_reverse:
        general_pattern.append(door_reverse_pattern_message)

    for k, v in qimen_grid_data.items():
        if k == 5: continue
        pattern = []
        solution = []

        heaven = v.get("grid_data").get("heaven")
        earth = v.get("grid_data").get("earth")

        additional_heaven = v.get("grid_data").get("additional_heaven")
        additional_earth = v.get("grid_data").get("additional_earth")

        god = v.get("grid_data").get("god")
        door = v.get("grid_data").get("door")
        grid_name = v.get("grid_name")
        head_door = v.get("head_door")

        star_attribute_status = v.get("star_attribute_status").get("star_to_month") in ["旺", "相", "休"] and v.get("star_attribute_status").get("star_to_grid") in ["旺", "相", "休"]
        door_attribute_status = v.get("door_attribute_status").get("month_to_door") in ["旺", "相", "休"] and v.get("door_attribute_status").get("grid_to_door") in ["旺", "相", "休"]

        hour_day_heaven_list = [bazi_hour_heaven, bazi_day_heaven]
        all_heaven_list = [bazi_year_heaven, bazi_month_heaven, bazi_day_heaven, bazi_hour_heaven]

        heaven_list = [heaven]
        if additional_heaven: heaven_list.append(additional_heaven)

        earth_list = [earth]
        if additional_earth: earth_list.append(additional_earth)

        if door == heaven_escape.get("door") and heaven_escape.get("heaven") in heaven_list and heaven_escape.get("earth") in earth_list:
            if heaven_escape_message not in pattern: pattern.append(heaven_escape_message)

        elif door == earth_escape.get("door") and earth_escape.get("earth") in earth_list and earth_escape.get("heaven") in heaven_list:
            if earth_escape_message not in pattern: pattern.append(earth_escape_message)

        elif door == human_escape.get("door") and human_escape.get("heaven") in heaven_list and human_escape.get("god") == god:
            if human_escape_message not in pattern: pattern.append(human_escape_message)

        for h in heaven_list:
            if bird_fall.get(h) in earth_list:
                if bird_fall_message not in pattern: pattern.append(bird_fall_message)
            if dragon_back.get(h) in earth_list:
                if dragon_back_message not in pattern: pattern.append(dragon_back_message)

        for t in three_warrior_get_door:
            if t.get("heaven") in heaven_list and t.get("earth") in earth_list and door == head_door and head_door in t.get("door"):
                if three_warrior_get_door_message not in pattern: pattern.append(three_warrior_get_door_message)
                break

        for l in lady_guard_door:
            if l.get("earth") in earth_list and door == head_door and head_door in l.get("door"):
                if lady_guard_door_message not in pattern: pattern.append(lady_guard_door_message)
                break

        for h in heaven_list:
            if snake_attack.get(h) in earth_list:
                if snake_attack_message not in pattern: pattern.append(snake_attack_message)
            if rooster_dive.get(h) in earth_list:
                if rooster_dive_message not in pattern: pattern.append(rooster_dive_message)
            if tiger_attack.get(h) in earth_list:
                if tiger_attack_message not in pattern: pattern.append(tiger_attack_message)
            if dragon_escape.get(h) in earth_list:
                if dragon_escape_message not in pattern: pattern.append(dragon_escape_message)

        for s in sky_net_four_bad:
            if s.get("heaven") in heaven_list and s.get("earth") in earth_list and grid_name in s.get("grid_name"):
                if sky_net_four_bad_message not in pattern: pattern.append(sky_net_four_bad_message)

        for s in sky_net_four_good:
            if s.get("heaven") in heaven_list and s.get("earth") in earth_list and grid_name in s.get("grid_name") and star_attribute_status and door_attribute_status:
                if sky_net_four_good_message not in pattern: pattern.append(sky_net_four_good_message)

        for s in heaven_in_tomb:
            for h in heaven_list:
                if h in s.get("heaven") and grid_name == s.get("grid_name") and h in THREE_GENERAL:
                    if heaven_in_tomb_message not in pattern: pattern.append(heaven_in_tomb_message)
                    if heaven_in_tomb_solution not in solution: solution.append(heaven_in_tomb_solution)
                    break

        for s in tiger_attack_in_grid:
            if god == s.get("god") and (s.get("heaven") in heaven_list or s.get("earth") in earth_list):
                if tiger_attack_in_grid_message not in pattern: pattern.append(tiger_attack_in_grid_message)
                if tiger_attack_in_grid_solution not in solution: solution.append(tiger_attack_in_grid_solution)
                break

        for s in door_attack:
            if door in s.get("door") and grid_name == s.get("grid_name"):
                if door_attack_message not in pattern: pattern.append(door_attack_message)
                if door_attack_solution not in solution: solution.append(door_attack_solution)
                break

        for s in six_slaughter:
            for h in heaven_list:
                if h in s.get("heaven") and grid_name == s.get("grid_name"):
                    if six_slaughter_message not in pattern: pattern.append(six_slaughter_message)
                    if six_slaughter_solution not in solution: solution.append(six_slaughter_solution)
                    break

        v["pattern"] = pattern
        v["solution"] = solution

    return general_pattern, qimen_grid_data

async def get_qimeng_rounds(trad_calendar: tuple, bazi: str, calendar: datetime):
    _, month_number, day_number, _ = trad_calendar
    bazi_list = bazi.split(" ")
    bazi_year = bazi_list[0]
    bazi_hour = bazi_list[3]
    bazi_year_number = earth_number_mapping.get(bazi_year[1])
    bazi_hour_number = earth_number_mapping.get(bazi_hour[1])
    
    # if bazi_hour_number == 1 and calendar.hour == 23:
    #     day_number += 1

    qimeng_rounds = (bazi_year_number + month_number + day_number + bazi_hour_number) % 9
    # print(f"bazi_year_number: {bazi_year_number}, month_number: {month_number}, day_number: {day_number}, bazi_hour_number: {bazi_hour_number}")
    return qimeng_rounds or 9

async def get_qimeng_earth_dict(qimeng_round: int, is_yin: bool):
    earth_rounds_heaven_dict = {}
    innate_earth_rounds_heaven_dict = {}
    round_number = qimeng_round

    for earth_round in EARTH_ROUNDS_HEAVEN:
        if round_number > 9: round_number = 1
        earth_rounds_heaven_dict[earth_round] = round_number
        if is_yin:
            innate_earth_rounds_heaven_dict[innate_number_yin_mapping.get(round_number)] = earth_round
            if round_number == 1: round_number = 9
            else: round_number -= 1
        else:
            innate_earth_rounds_heaven_dict[innate_number_mapping.get(round_number)] = earth_round
            round_number += 1

    return earth_rounds_heaven_dict, innate_earth_rounds_heaven_dict

async def get_qimeng_heaven_dict(qimeng_earth_dict, innate_qimeng_earth_dict, bazi_hour: str, is_yin: bool):
    original_bazi_hour_heaven = bazi_hour[0]
    bazi_hour_heaven = bazi_hour[0]
    heaven_heaven_dict = {}
    six_jia_head = None

    for six_jia_key, six_jia_list in six_jia_mapping.items():
        if bazi_hour in six_jia_list:
            six_jia_head = six_jia_key
            break

    if original_bazi_hour_heaven == "甲":
        bazi_hour_heaven = six_jia_head

    start_number = qimeng_earth_dict.get(bazi_hour_heaven)
    six_jia_head_number = qimeng_earth_dict.get(six_jia_head)

    if start_number == QIMEN_CENTER_GRID:
        start_number = QIMEN_REPLACEMENT_GRID

    reorder_number = start_number
    reorder_head = six_jia_head

    if six_jia_head_number == QIMEN_CENTER_GRID:
        for key, value in qimeng_earth_dict.items():
            if value == QIMEN_REPLACEMENT_GRID:
                reorder_head = key
                break

    if six_jia_head_number == QIMEN_CENTER_GRID and start_number == QIMEN_REPLACEMENT_GRID:
        for key, value in qimeng_earth_dict.items():
            if value == reorder_number:
                reorder_head = key
                break
        return qimeng_earth_dict, start_number, six_jia_head, reorder_head

    if is_yin: grid_order_list = reorder_list(GRIDS_NUMBER_YIN, reorder_number)
    else: grid_order_list = reorder_list(GRIDS_NUMBER_YANG, reorder_number)

    sorted_innate_qimeng_earth_dict = dict(sorted(innate_qimeng_earth_dict.items()))
    innate_qimeng_earth_heaven_list = list(sorted_innate_qimeng_earth_dict.values())
    new_innate_qimeng_earth_heaven_list = reorder_list(innate_qimeng_earth_heaven_list, reorder_head, "str", reverse=True)

    for i, earth_heaven in enumerate(new_innate_qimeng_earth_heaven_list):
        if i == len(grid_order_list): grid_order = 5
        else: grid_order = grid_order_list[i]
        heaven_heaven_dict[earth_heaven] = grid_order

    return heaven_heaven_dict, start_number, six_jia_head, reorder_head

async def get_qimeng_god_dict(start_number: int, is_yin: bool):
    qimeng_god_dict = {}
    if is_yin: grid_order_list = reorder_list(GRIDS_NUMBER_YIN, start_number)
    else: grid_order_list = reorder_list(GRIDS_NUMBER_YANG, start_number)

    for i, god in enumerate(GOD):
        qimeng_god_dict[god] = grid_order_list[i]
    return qimeng_god_dict

async def get_qimeng_star_dict(innate_position: int, qimeng_god_dict: dict, is_yin: bool):
    qimeng_star_dict = {}
    head_star = STAR[innate_position - 1]
    new_star_list = reorder_list(STAR, head_star)
    god_position_list = list(qimeng_god_dict.values())

    if is_yin:
        shuffle_index = 0
        for key, value in qimeng_god_dict.items():
            if key == "值符":
                shuffle_index = value
                break
        god_position_list = reorder_list(god_position_list, shuffle_index, reverse=True)

    for i, star in enumerate(new_star_list):
        if i < len(god_position_list):
            qimeng_star_dict[star] = god_position_list[i]
    return qimeng_star_dict, head_star

async def get_qimeng_door_dict(six_jia_head_position: int, innate_position: int, bazi_hour: str, is_yin: bool, qimeng_heaven_dict: dict):
    # print(f"six_jia_head_position: {six_jia_head_position}, innate_position: {innate_position}, bazi_hour: {bazi_hour}, is_yin: {is_yin}, qimeng_heaven_dict: {qimeng_heaven_dict}")

    # 值使門從「旬首」所在宮位起算。陽遁順九宮數字，陰遁逆九宮數字跳宮。時辰每走一個，宮位跳一格，數到出生「時支」落下的宮位。
    # - 將值使門放入該宮後，其餘八門按照「八門轉盤順序」順時針環繞填入八宮。
    # if the bazi_hour_heaven is 甲, then need to find the six_jia_head
    hour_heaven = bazi_hour[0]
    if hour_heaven == "甲":
        for six_jia_key, six_jia_list in six_jia_mapping.items():
            if bazi_hour in six_jia_list:
                hour_heaven = six_jia_key
                break
        # find the palace (grid number) where the hour_heaven is in
        bazi_hour_heaven_position = qimeng_heaven_dict.get(hour_heaven)
        if bazi_hour_heaven_position == QIMEN_CENTER_GRID:
            bazi_hour_heaven_position = QIMEN_REPLACEMENT_GRID

        # 甲時 is 伏吟: every door is at home, so the ring runs clockwise in 陰遁 too
        grid_order_list = reorder_list(GRIDS_NUMBER_YANG, bazi_hour_heaven_position)
        head_door = DOOR[innate_position - 1]
        new_door_list = reorder_list(DOOR, head_door)

        # return the door re-ordered list
        qimeng_door_dict = {}
        for i, door in enumerate(new_door_list):
            if i < len(grid_order_list):
                qimeng_door_dict[door] = grid_order_list[i]

        return qimeng_door_dict, head_door
        
    qimeng_door_dict = {}
    bazi_hour_heaven = bazi_hour[0]
    hour_index = HEAVEN.index(bazi_hour_heaven)

    if is_yin:
        head_door_position = six_jia_head_position - hour_index
        if head_door_position <= 0: head_door_position += 9
    else:
        head_door_position = six_jia_head_position + hour_index
        if head_door_position > 9: head_door_position -= 9

    if head_door_position == 5: head_door_position = 2

    grid_order_list = reorder_list(GRIDS_NUMBER_YANG, head_door_position)
    head_door = DOOR[innate_position - 1]
    new_door_list = reorder_list(DOOR, head_door)

    for i, door in enumerate(new_door_list):
        if i < len(grid_order_list):
            qimeng_door_dict[door] = grid_order_list[i]

    return qimeng_door_dict, head_door

async def get_qimeng_dark_heaven_dict(qimeng_heaven_dict, qimeng_star_dict, qimeng_door_dict: dict, bazi_hour_heaven: str, is_yin: bool, extract_value: int = 5):
    dark_heaven_dict = {}
    tian_rui_dict = {}
    dark_tian_rui_dict = {}
    dark_tian_rui_number = None

    extract_heaven = None
    tian_rui_heaven = []
    tian_rui_grid_number = qimeng_star_dict.get("天芮")
    new_qimeng_heaven_dict = {}

    if is_yin:
        sorted_heaven = bazi_hour_heaven
        for heaven, index in qimeng_heaven_dict.items():
            if index == tian_rui_grid_number: tian_rui_heaven.append(heaven)
            elif index == extract_value:
                extract_heaven = heaven
                tian_rui_heaven.append(heaven)
                continue
            new_qimeng_heaven_dict[heaven] = index

        if extract_heaven == bazi_hour_heaven:
            for key, value in new_qimeng_heaven_dict.items():
                if value == tian_rui_grid_number:
                    sorted_heaven = key
                    break

        dark_heaven_list = reorder_list(list(new_qimeng_heaven_dict.keys()), sorted_heaven, reverse=True)
    else:
        dark_heaven = None
        for heaven, index in qimeng_heaven_dict.items():
            if index == tian_rui_grid_number:
                dark_heaven = heaven
                tian_rui_heaven.append(heaven)
            elif index == extract_value:
                extract_heaven = heaven
                tian_rui_heaven.append(heaven)
                continue
            new_qimeng_heaven_dict[heaven] = innate_number_mapping[index]

        new_qimeng_heaven_dict = dict(sorted(new_qimeng_heaven_dict.items(), key=lambda x: x[1]))

        if bazi_hour_heaven == extract_heaven:
            dark_heaven_list = reorder_list(list(new_qimeng_heaven_dict.keys()), dark_heaven)
        else:
            dark_heaven_list = reorder_list(list(new_qimeng_heaven_dict.keys()), bazi_hour_heaven)

    tian_rui_dict = {extract_heaven: tian_rui_grid_number}
    qimeng_door_dict_list = list(qimeng_door_dict.values())

    for i, key in enumerate(dark_heaven_list):
        if i < len(qimeng_door_dict_list):
            dark_heaven_dict[key] = qimeng_door_dict_list[i]
        if key in tian_rui_heaven:
            dark_tian_rui_number = qimeng_door_dict_list[i]

    for key in tian_rui_heaven:
        dark_tian_rui_dict[key] = dark_tian_rui_number

    return dark_heaven_dict, tian_rui_dict, dark_tian_rui_dict

async def get_horse_hour(bazi_hour: str):
    if not bazi_hour or len(bazi_hour) < 2: return None
    bazi_hour_earth = bazi_hour[1]
    for key, value in horse_hour_mapping.items():
        if bazi_hour_earth in value: return key
    return None

async def get_empty_space(six_jia_head: str):
    for key, value in empty_space_mapping.items():
        if six_jia_head == key: return value
    return None

async def get_twelve_life_cycle(heaven: str):
    life_cycle_dict = {}
    earth_branch_list = None
    for h, b in heaven_to_twelve_life_cycle_mapping.items():
        if h == heaven:
            is_yin = heaven in HEAVEN_YIN
            earth_branch_list = reorder_list(EARTH, b, reverse=is_yin)
            break

    if not earth_branch_list: return {}
    for i, e in enumerate(earth_branch_list):
        if i < len(TWELVE_LIFE_CYCLE_MAPPING):
            life_cycle_dict[e] = TWELVE_LIFE_CYCLE_MAPPING[i]
    return life_cycle_dict

async def get_is_yin(coming_solar_term: tuple):
    coming_solar_term_name = coming_solar_term[0]
    coming_solar_term_number = solar_term_mapping.get(coming_solar_term_name)
    return coming_solar_term_number > SOLAR_TERM_YIN_THRESHOLD

def reorder_list(lst, item, type="num", reverse=False):
    if item not in lst: return lst
    idx = lst.index(item)
    if type == "str":
        first_element = lst[0]
        if idx == 0: return lst[1:] + [first_element]
        else: return [item] + lst[idx + 1 :] + lst[1:idx] + [first_element]
    result = [item] + lst[idx + 1 :] + lst[:idx]
    if reverse: return [item] + result[1:][::-1]
    return result

def get_attribute_status(a: str, b: str, is_prediction: bool = False):
    if a == b: return "相"
    elif a == "金" and b == "水": return "旺"
    elif a == "木" and b == "火": return "旺"
    elif a == "水" and b == "木": return "旺"
    elif a == "火" and b == "土": return "旺"
    elif a == "土" and b == "金": return "旺"
    elif is_prediction:
        if a == "金" and b == "火": return "剋"
        elif a == "木" and b == "金": return "剋"
        elif a == "水" and b == "木": return "剋"
        elif a == "火" and b == "水": return "剋"
        elif a == "土" and b == "木": return "剋"
    return "衰弱"

