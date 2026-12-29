import sxtwl
import datetime
import logging

logger = logging.getLogger(__name__)

Gan = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
Zhi = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
jqmc = ["冬至", "小寒", "大寒", "立春", "雨水", "驚蟄", "春分", "清明", "穀雨", "立夏", "小滿", "芒種", "夏至", "小暑", "大暑", "立秋", "處暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪"]
jq12 = ["小寒", "立春", "驚蟄", "清明", "立夏", "芒種", "小暑", "立秋", "白露", "寒露", "立冬", "大雪"]

async def get_lunar_date_detail(date: datetime.datetime):

    date_hour = date.hour
    # check if date.hour >= 23:00, then add 1 day
    if date_hour >= 23:
        date = date + datetime.timedelta(days=1)
        date_hour = 0

    day = sxtwl.fromSolar(date.year, date.month, date.day)
    
    yTG = day.getYearGZ()
    mTG = day.getMonthGZ()
    dTG = day.getDayGZ()
    hTG = day.getHourGZ(date_hour)
    
    yStr = Gan[yTG.tg] + Zhi[yTG.dz]
    mStr = Gan[mTG.tg] + Zhi[mTG.dz]
    dStr = Gan[dTG.tg] + Zhi[dTG.dz]
    hStr = Gan[hTG.tg] + Zhi[hTG.dz]
    
    bazi = f"{yStr} {mStr} {dStr} {hStr}"

    lunarYear = day.getLunarYear()
    lunarMonth = day.getLunarMonth()
    lunarDay = day.getLunarDay()
    isLeap = day.isLunarLeap()
    
    # print(f"date_hour: {date_hour}")
    # print(f"date.day: {date.day}")
    # print(f"lunarDay: {lunarDay}")
    # print(f"dTG: {dTG}")
    # print(f"dStr: {dStr}")
    # print(f"bazi: {bazi}")

    # Current Jieqi: the latest one on or before this day
    current_jq = None
    for i in range(0, 20):
        target = date - datetime.timedelta(days=i)
        past_day = sxtwl.fromSolar(target.year, target.month, target.day)
        if past_day.hasJieQi():
            current_jq = jqmc[past_day.getJieQi()]
            break

    # Next Jieqi
    next_jq = None
    next_jq_date = None
    next_jq12 = None
    next_jq12_date = None

    for i in range(1, 30):
        target = date + datetime.timedelta(days=i)
        next_day = sxtwl.fromSolar(target.year, target.month, target.day)
        if next_day.hasJieQi():
            next_jq_num = next_day.getJieQi()
            next_jq = jqmc[next_jq_num]
            next_jq_date = target
            
            # check is it 12 jieqi
            if next_jq in jq12:
                next_jq12 = next_jq
                next_jq12_date = next_jq_date
            else:
                while next_jq12 is None:
                    i += 1
                    target = date + datetime.timedelta(days=i)
                    next_day = sxtwl.fromSolar(target.year, target.month, target.day)
                    next_jq_num = next_day.getJieQi()
                    if next_day.hasJieQi() and jqmc[next_jq_num] in jq12:
                        next_jq12 = jqmc[next_jq_num]
                        next_jq12_date = target
                        break
            break
            
    dic = {
        "日期": date,
        "農曆數字": (
            lunarYear,
            lunarMonth,
            lunarDay,
            "闰" if isLeap else "",
        ),
        "八字": bazi,
        "本節氣": current_jq,
        "下一節氣": (next_jq, next_jq_date, next_jq_date.year if next_jq_date else None),
        "下一12節氣": (next_jq12, next_jq12_date, next_jq12_date.year if next_jq12_date else None),
    }
    return dic
