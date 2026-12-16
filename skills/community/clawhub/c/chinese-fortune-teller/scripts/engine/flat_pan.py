from datetime import datetime

from services.qimen_service import get_qimen


async def flat_pan(dt: datetime) -> dict:
    data = await get_qimen(dt)
    # print(f"data: {data}")

    # Map to kinqimen flat format for frontend compatibility
    pan_data = {
        "排局": f"{'陰' if data['is_yin'] else '陽'}遁{data['qimeng_rounds']}局",
        "節氣": data['lunar_date_detail']['下一節氣'][0] if data['lunar_date_detail'] else "",
        "下一12節氣": data['lunar_date_detail']['下一12節氣'] if data['lunar_date_detail'] else None,
        "日期": dt,
        "干支": data['bazi'],
        "排盤方式": "陰盤",
        "天盤": {},
        "地盤": {},
        "寄宮天盤": {},
        "寄宮地盤": {},
        "暗干": {},
        "門": {},
        "星": {},
        "神": {},
        "旬空": {
            "時空": "".join(data.get("empty_space", [])),
            "日空": ""
        },
        "馬星": {
            "驛馬": data.get("hour_horse", "")
        },
        "值符值使": {
            "值符星宮": [data.get("head_star", ""), ""],
            "值使門宮": [data.get("head_door", ""), ""]
        },
        "長生運": {
            "天盤": {},
            "地盤": {},
            "寄宮天盤": {},
            "寄宮地盤": {}
        },
        "整體格局": data.get("general_pattern", [])
    }

    # Initialize new dictionaries for the extra attributes
    pan_data["九星旺衰_月"] = {}
    pan_data["九星旺衰_宮"] = {}
    pan_data["八門旺衰_月"] = {}
    pan_data["八門旺衰_宮"] = {}
    pan_data["格局"] = {}
    pan_data["化解"] = {}

    for k, v in data['qimen_grid_data'].items():
        if k == 5: continue
        
        # Normalize simplified characters to traditional as expected by the UI
        palace = v['grid_name']
        if palace == '离': palace = '離'
        if palace == '兑': palace = '兌'
        
        grid_data = v['grid_data']

        sky = grid_data.get('heaven')
        earth = grid_data.get('earth')
        dark_heaven = grid_data.get('dark_heaven')
        additional_heaven = grid_data.get('additional_heaven')
        additional_earth = grid_data.get('additional_earth')

        if sky: pan_data["天盤"][palace] = sky
        if earth: pan_data["地盤"][palace] = earth
        if dark_heaven: pan_data["暗干"][palace] = dark_heaven
        if additional_heaven: pan_data["寄宮天盤"][palace] = additional_heaven
        if additional_earth: pan_data["寄宮地盤"][palace] = additional_earth

        door = grid_data.get('door')
        # Kinqimen UI uses short names: "開" not "開門"
        if door: pan_data["門"][palace] = door[0] if door.endswith("門") else door

        star = grid_data.get('star')
        if star: pan_data["星"][palace] = star[1] if star.startswith("天") else star

        god = grid_data.get('god')
        if god: pan_data["神"][palace] = god[1] if god in ["九天", "九地", "太陰", "六合"] else god[0]

        # Detailed analysis attributes mapping
        star_attr = v.get("star_attribute_status", {})
        if star_attr:
            pan_data["九星旺衰_月"][palace] = star_attr.get("star_to_month", "")
            pan_data["九星旺衰_宮"][palace] = star_attr.get("star_to_grid", "")
            
        door_attr = v.get("door_attribute_status", {})
        if door_attr:
            pan_data["八門旺衰_月"][palace] = door_attr.get("month_to_door", "")
            pan_data["八門旺衰_宮"][palace] = door_attr.get("grid_to_door", "")

        pan_data["格局"][palace] = v.get("pattern", [])
        pan_data["化解"][palace] = v.get("solution", [])

        # Capture the zhifu / zhishi palace properly
        if star == data.get("head_star"):
            pan_data["值符值使"]["值符星宮"][1] = palace
        if door == data.get("head_door"):
            pan_data["值符值使"]["值使門宮"][1] = palace

        pan_data["長生運"]["天盤"][palace] = {sky: next((list(item.values())[0] for item in v.get("twelve_life_cycle", []) if sky in item), "") if v.get("twelve_life_cycle") else ""}
        if additional_heaven: pan_data["長生運"]["寄宮天盤"][palace] = {additional_heaven: next((list(item.values())[0] for item in v.get("twelve_life_cycle", []) if additional_heaven in item), "") if v.get("twelve_life_cycle") and additional_heaven else ""}
        pan_data["長生運"]["地盤"][palace] = {earth: next((list(item.values())[0] for item in v.get("coming_twelve_life_cycle", []) if earth in item), "") if v.get("coming_twelve_life_cycle") else ""}
        if additional_earth: pan_data["長生運"]["寄宮地盤"][palace] = {additional_earth: next((list(item.values())[0] for item in v.get("coming_twelve_life_cycle", []) if additional_earth in item), "") if v.get("coming_twelve_life_cycle") and additional_earth else ""}

    return pan_data
