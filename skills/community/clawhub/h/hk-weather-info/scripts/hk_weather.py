#!/usr/bin/env python3
"""Hong Kong weather client for the Hong Kong Observatory OpenData API."""

import argparse
import csv
import io
import json
import math
import os
import random
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

VERSION = "1.2.0"
BASE_URL = "https://data.weather.gov.hk/weatherAPI/opendata/weather.php"
CSV_URLS = {
    "en": "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_1min_temperature.csv",
    "tc": "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_1min_temperature_uc.csv",
    "sc": "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_1min_temperature_sc.csv",
}
HKT = timezone(timedelta(hours=8), "HKT")
MAX_CACHE_AGE_SECONDS = 30 * 60
MAX_RESPONSE_BYTES = 5 * 1024 * 1024
CSV_MAX_RETRIES = 2
CSV_RETRY_BASE_SECONDS = 0.25
CSV_STALE_AFTER_SECONDS = 10 * 60
LANG_CHOICES = ("tc", "en", "sc")
DATASET_TTLS = {
    "rhrread": 10 * 60,
    "flw": 15 * 60,
    "fnd": 30 * 60,
    "warnsum": 2 * 60,
    "warningInfo": 2 * 60,
    "swt": 2 * 60,
    "1min_temperature": 60,
}

LABELS = {
    "tc": {
        "title": "香港天氣",
        "region": "地區",
        "language": "語言",
        "current": "目前天氣",
        "forecast": "天氣預測",
        "warnings": "天氣警告及特別提示",
        "active_warnings": "生效警告",
        "no_warnings": "目前沒有生效警告",
        "warnings_unavailable": "警告資料暫時無法取得；不能確認目前是否有生效警告",
        "warnings_stale": "警告資料已過時，不能確認目前是否有生效警告",
        "special_tips": "特別天氣提示",
        "no_tips": "目前沒有特別天氣提示",
        "tips_stale": "特別天氣提示資料已過時，不能確認目前狀況",
        "tips_unavailable": "特別天氣提示資料暫時無法取得",
        "temperature": "氣溫",
        "reference_temperature": "天文台參考氣溫",
        "temperature_range": "全港測站氣溫範圍",
        "humidity": "相對濕度",
        "rainfall": "雨量",
        "rainfall_period": "雨量時段",
        "rainfall_highest": "最高錄得雨量",
        "rainfall_zero": "個測站錄得 0 毫米",
        "uv": "紫外線指數",
        "weather": "天氣狀況",
        "updated": "資料更新時間",
        "recorded": "觀測時間",
        "station": "測站",
        "alternatives": "其他可選測站",
        "general_situation": "天氣概況",
        "forecast_description": "天氣預測",
        "outlook": "天氣展望",
        "wind": "風向及風勢",
        "max_temp": "最高氣溫",
        "min_temp": "最低氣溫",
        "max_humidity": "最高相對濕度",
        "min_humidity": "最低相對濕度",
        "rain_chance": "顯著降雨機率",
        "stale": "以下資料可能已過時",
        "partial": "部分資料未能取得",
        "unavailable": "資料暫時無法取得",
        "region_not_found": "找不到符合的地區或測站",
        "ambiguous": "地區名稱不明確，請選擇",
        "forecast_unavailable": "所選日期不在天文台目前提供的九天天氣預測範圍內，預測資料暫不可用",
        "forecast_data_unavailable": "天氣預測資料暫時無法取得",
        "one_minute_mean": "自動氣象站平均氣溫（未加權）",
        "stations_used": "個測站",
        "minimum": "最低",
        "maximum": "最高",
        "row_exclusions": "無效 CSV 資料列",
        "not_available": "暫無資料",
        "no_rain": "所有有資料的測站均錄得 0 毫米",
        "cache_issue": "快取處理出現問題",
        "dataset_current": "目前天氣",
        "dataset_forecast": "天氣預測",
        "dataset_forecast9": "九天天氣預測",
        "dataset_warnings": "天氣警告",
        "dataset_warning_details": "警告詳情",
        "dataset_tips": "特別天氣提示",
        "dataset_temperature": "一分鐘氣溫",
        "dataset_other": "資料",
        "minimum_temp_note": "最低氣溫資料",
        "daily_rain_note": "今日雨量資料",
        "cyclone_info": "熱帶氣旋資訊",
        "rainstorm_reminder": "暴雨提示",
        "regional_measurement_unavailable": "部分地區測量資料暫不可用",
        "regional_station_unavailable": "找不到該地區的一分鐘氣溫測站，未改用全港平均",
        "territory_reference": "（全港參考資料，非地區測量）",
        "today": "今日",
        "tomorrow": "明日",
        "icon_unknown": "天文台天氣圖示描述未能識別",
        "hko_reference": "香港天文台",
        "general_hk": "全港",
    },
    "sc": {
        "title": "香港天气",
        "region": "地区",
        "language": "语言",
        "current": "目前天气",
        "forecast": "天气预报",
        "warnings": "天气警告及特别提示",
        "active_warnings": "生效警告",
        "no_warnings": "目前没有生效警告",
        "warnings_unavailable": "警告资料暂时无法取得；不能确认目前是否有生效警告",
        "warnings_stale": "警告资料已经过时，不能确认目前是否有生效警告",
        "special_tips": "特别天气提示",
        "no_tips": "目前没有特别天气提示",
        "tips_stale": "特别天气提示资料已经过时，不能确认目前状况",
        "tips_unavailable": "特别天气提示资料暂时无法取得",
        "temperature": "气温",
        "reference_temperature": "天文台参考气温",
        "temperature_range": "全港测站气温范围",
        "humidity": "相对湿度",
        "rainfall": "雨量",
        "rainfall_period": "雨量时段",
        "rainfall_highest": "最高录得雨量",
        "rainfall_zero": "个测站录得 0 毫米",
        "uv": "紫外线指数",
        "weather": "天气状况",
        "updated": "资料更新时间",
        "recorded": "观测时间",
        "station": "测站",
        "alternatives": "其他可选测站",
        "general_situation": "天气概况",
        "forecast_description": "天气预报",
        "outlook": "天气展望",
        "wind": "风向及风势",
        "max_temp": "最高气温",
        "min_temp": "最低气温",
        "max_humidity": "最高相对湿度",
        "min_humidity": "最低相对湿度",
        "rain_chance": "显著降雨概率",
        "stale": "以下资料可能已经过时",
        "partial": "部分资料未能取得",
        "unavailable": "资料暂时无法取得",
        "region_not_found": "找不到符合的地区或测站",
        "ambiguous": "地区名称不明确，请选择",
        "forecast_unavailable": "所选日期不在天文台目前提供的九天天气预报范围内，预报资料暂不可用",
        "forecast_data_unavailable": "天气预报资料暂时无法取得",
        "one_minute_mean": "自动气象站平均气温（未加权）",
        "stations_used": "个测站",
        "minimum": "最低",
        "maximum": "最高",
        "row_exclusions": "无效 CSV 数据行",
        "not_available": "暂无资料",
        "no_rain": "所有有资料的测站均录得 0 毫米",
        "cache_issue": "缓存处理出现问题",
        "dataset_current": "目前天气",
        "dataset_forecast": "天气预报",
        "dataset_forecast9": "九天天气预报",
        "dataset_warnings": "天气警告",
        "dataset_warning_details": "警告详情",
        "dataset_tips": "特别天气提示",
        "dataset_temperature": "一分钟气温",
        "dataset_other": "资料",
        "minimum_temp_note": "最低气温资料",
        "daily_rain_note": "今日雨量资料",
        "cyclone_info": "热带气旋资讯",
        "rainstorm_reminder": "暴雨提示",
        "regional_measurement_unavailable": "部分地区测量资料暂不可用",
        "regional_station_unavailable": "找不到该地区的一分钟气温测站，未改用全港平均",
        "territory_reference": "（全港参考资料，非地区测量）",
        "today": "今天",
        "tomorrow": "明天",
        "icon_unknown": "天文台天气图示描述无法识别",
        "hko_reference": "香港天文台",
        "general_hk": "全港",
    },
    "en": {
        "title": "Hong Kong Weather",
        "region": "Region",
        "language": "Language",
        "current": "Current Weather",
        "forecast": "Weather Forecast",
        "warnings": "Weather Warnings and Special Tips",
        "active_warnings": "Active warnings",
        "no_warnings": "No active warnings",
        "warnings_unavailable": "Warning data is unavailable; active warnings cannot be confirmed",
        "warnings_stale": "Warning data is stale; current active warnings cannot be confirmed",
        "special_tips": "Special weather tips",
        "no_tips": "No active special weather tips",
        "tips_stale": "Special weather-tip data is stale; current tips cannot be confirmed",
        "tips_unavailable": "Special weather-tip data is unavailable",
        "temperature": "Temperature",
        "reference_temperature": "HKO reference temperature",
        "temperature_range": "Territory station temperature range",
        "humidity": "Relative humidity",
        "rainfall": "Rainfall",
        "rainfall_period": "Rainfall period",
        "rainfall_highest": "Highest recorded rainfall",
        "rainfall_zero": "stations recorded 0 mm",
        "uv": "UV index",
        "weather": "Conditions",
        "updated": "Updated",
        "recorded": "Observed",
        "station": "Station",
        "alternatives": "Other available stations",
        "general_situation": "General situation",
        "forecast_description": "Forecast",
        "outlook": "Outlook",
        "wind": "Wind",
        "max_temp": "Maximum temperature",
        "min_temp": "Minimum temperature",
        "max_humidity": "Maximum relative humidity",
        "min_humidity": "Minimum relative humidity",
        "rain_chance": "Probability of significant rain",
        "stale": "Some data may be stale",
        "partial": "Some data could not be retrieved",
        "unavailable": "Data is temporarily unavailable",
        "region_not_found": "No matching region or station was found",
        "ambiguous": "The region name is ambiguous; choose one",
        "forecast_unavailable": "The selected date is outside the Observatory's current nine-day forecast range; forecast data is unavailable",
        "forecast_data_unavailable": "Forecast data could not be retrieved",
        "one_minute_mean": "Automatic-station mean temperature (unweighted)",
        "stations_used": "stations",
        "minimum": "Minimum",
        "maximum": "Maximum",
        "row_exclusions": "invalid CSV rows",
        "not_available": "Not available",
        "no_rain": "All stations with data recorded 0 mm",
        "cache_issue": "Cache handling issue",
        "dataset_current": "Current weather",
        "dataset_forecast": "Forecast",
        "dataset_forecast9": "Nine-day forecast",
        "dataset_warnings": "Warnings",
        "dataset_warning_details": "Warning details",
        "dataset_tips": "Special weather tips",
        "dataset_temperature": "One-minute temperature",
        "dataset_other": "Data",
        "minimum_temp_note": "Minimum-temperature information",
        "daily_rain_note": "Today's rainfall information",
        "cyclone_info": "Tropical-cyclone information",
        "rainstorm_reminder": "Rainstorm reminder",
        "regional_measurement_unavailable": "Some regional measurements are unavailable",
        "regional_station_unavailable": "No 1-minute station matched this region; the territory mean was not substituted",
        "territory_reference": "(territory-wide reference, not a regional measurement)",
        "today": "Today",
        "tomorrow": "Tomorrow",
        "icon_unknown": "HKO weather-icon description unavailable",
        "hko_reference": "Hong Kong Observatory",
        "general_hk": "Hong Kong",
    },
}

ICON_DESCRIPTIONS = {
    50: ("Sunny periods", "短暫陽光", "短暂阳光"),
    51: ("Sunny intervals", "間有陽光", "间有阳光"),
    52: ("Sunny periods", "短暫陽光", "短暂阳光"),
    53: ("Sunny intervals", "間有陽光", "间有阳光"),
    54: ("Sunny periods", "短暫陽光", "短暂阳光"),
    60: ("Cloudy", "多雲", "多云"),
    61: ("Overcast", "密雲", "密云"),
    62: ("Light rain", "微雨", "微雨"),
    63: ("Rain", "雨", "雨"),
    64: ("Heavy rain", "大雨", "大雨"),
    65: ("Showers", "驟雨", "骤雨"),
    70: ("Sunny periods", "短暫陽光", "短暂阳光"),
    71: ("Sunny intervals", "間有陽光", "间有阳光"),
    72: ("Sunny periods", "短暫陽光", "短暂阳光"),
    73: ("Sunny intervals", "間有陽光", "间有阳光"),
    74: ("Sunny periods", "短暫陽光", "短暂阳光"),
    75: ("Sunny intervals", "間有陽光", "间有阳光"),
    76: ("Sunny periods", "短暫陽光", "短暂阳光"),
    77: ("Sunny intervals", "間有陽光", "间有阳光"),
    80: ("Thunderstorms", "雷暴", "雷暴"),
    81: ("Thunderstorms", "雷暴", "雷暴"),
    82: ("Thunderstorms", "雷暴", "雷暴"),
    83: ("Thunderstorms", "雷暴", "雷暴"),
    84: ("Thunderstorms", "雷暴", "雷暴"),
    85: ("Thunderstorms", "雷暴", "雷暴"),
    90: ("Cold weather", "寒冷天氣", "寒冷天气"),
    91: ("Hot weather", "酷熱天氣", "酷热天气"),
    92: ("Rainstorm", "暴雨", "暴雨"),
    93: ("Thunderstorms", "雷暴", "雷暴"),
}


def _place(
    place_id,
    aliases,
    preferred_temp,
    alternative_temp=(),
    rain_aliases=None,
    preferred_rain=None,
    alternative_rain=(),
    extra_aliases=(),
    display_names=None,
):
    rainfall_names = tuple(aliases if rain_aliases is None else rain_aliases)
    return {
        "id": place_id,
        "aliases": tuple(aliases),
        "display_names": tuple(display_names or aliases[:3]),
        "preferred_temp": tuple(preferred_temp),
        "alternative_temp": tuple(alternative_temp),
        "rain_aliases": rainfall_names,
        "preferred_rain": tuple(preferred_rain) if preferred_rain is not None else rainfall_names,
        "alternative_rain": tuple(alternative_rain),
        "extra_aliases": tuple(extra_aliases),
    }


REGION_REGISTRY = (
    _place("hko-reference", ("Hong Kong Observatory", "天文台", "香港天文台"),
           ("Hong Kong Observatory", "天文台", "香港天文台"), (), ()),
    _place("north-district", ("North District", "北區", "北区"),
           ("Ta Kwu Ling", "打鼓嶺", "打鼓岭"),
           ("Sheung Shui", "上水"), ("North District", "北區", "北区")),
    _place("islands", ("Islands District", "離島區", "离岛区"),
           ("Chek Lap Kok", "赤鱲角", "赤腊角"),
           ("Cheung Chau", "長洲", "长洲", "Peng Chau", "坪洲", "Waglan Island", "橫瀾島", "横澜岛"),
           ("Islands District", "離島區", "离岛区")),
    _place("kowloon-city", ("Kowloon City", "九龍城", "九龙城"),
           ("Kowloon City", "九龍城", "九龙城"), (), ("Kowloon City", "九龍城", "九龙城")),
    _place("tsuen-wan", ("Tsuen Wan", "荃灣", "荃湾"), ("Tsuen Wan Ho Koon", "荃灣可觀", "荃湾可观"),
           ("Tsuen Wan Shing Mun Valley", "荃灣城門谷", "荃湾城门谷"), ("Tsuen Wan", "荃灣", "荃湾")),
    _place("central", ("Central", "中環", "中环"), ("Hong Kong Park", "香港公園", "香港公园"),
           (), ("Central & Western District", "中西區", "中西区")),
    _place("kowloon", ("Kowloon", "九龍", "九龙"), ("King's Park", "京士柏"),
           ("Kowloon City", "Wong Tai Sin", "Sham Shui Po", "Kwun Tong", "Kai Tak Runway Park",
            "九龍城", "黃大仙", "深水埗", "觀塘", "啟德跑道公園"),
           ("Yau Tsim Mong", "Sham Shui Po", "Kowloon City", "Wong Tai Sin", "Kwun Tong",
            "油尖旺", "深水埗", "九龍城", "黃大仙", "觀塘"),
           preferred_rain=("Yau Tsim Mong", "油尖旺"),
           alternative_rain=(("Sham Shui Po", "深水埗"), ("Kowloon City", "九龍城", "九龙城"),
                             ("Wong Tai Sin", "黃大仙", "黄大仙"), ("Kwun Tong", "觀塘", "观塘"))),
    _place("hong-kong-island", ("Hong Kong Island", "港島", "香港島"),
           ("Hong Kong Park", "香港公園", "香港公园"),
           ("Wong Chuk Hang", "Shau Kei Wan", "Happy Valley", "Stanley", "山頂", "黄竹坑",
            "黃竹坑", "筲箕灣", "筲箕湾", "跑馬地", "跑马地", "赤柱"),
           ("Central & Western District", "Eastern District", "Southern District", "Wan Chai",
            "中西區", "中西区", "東區", "东区", "南區", "南区", "灣仔", "湾仔"),
           preferred_rain=("Central & Western District", "中西區", "中西区"),
           alternative_rain=(("Eastern District", "東區", "东区"), ("Southern District", "南區", "南区"),
                             ("Wan Chai", "灣仔", "湾仔")),
           extra_aliases=("香港岛",),
           display_names=("Hong Kong Island", "香港島", "香港岛")),
    _place("yuen-long", ("Yuen Long", "元朗"), ("Yuen Long Park", "元朗公園", "元朗公园"),
           (), ("Yuen Long", "元朗")),
    _place("tuen-mun", ("Tuen Mun", "屯門", "屯门"), ("Tuen Mun", "屯門", "屯门"), (), ("Tuen Mun", "屯門", "屯门")),
    _place("sha-tin", ("Sha Tin", "沙田"), ("Sha Tin", "沙田"), (), ("Sha Tin", "沙田")),
    _place("tai-po", ("Tai Po", "大埔"), ("Tai Po", "大埔"),
           ("Tai Mei Tuk", "大美督"), ("Tai Po", "大埔")),
    _place("tsing-yi", ("Tsing Yi", "青衣"), ("Tsing Yi", "青衣"), (), ("Kwai Tsing", "葵青")),
    _place("kwai-tsing", ("Kwai Tsing", "葵青"), ("Tsing Yi", "青衣"), (), ("Kwai Tsing", "葵青")),
    _place("kwun-tong", ("Kwun Tong", "觀塘", "观塘"), ("Kwun Tong", "觀塘", "观塘"), (),
           ("Kwun Tong", "觀塘", "观塘"),
           extra_aliases=("Ngau Tau Kok", "牛頭角", "牛头角", "Sau Mau Ping", "秀茂坪",
                          "Shun Lee", "順利", "顺利")),
    _place("mong-kok", ("Mong Kok", "旺角"), ("King's Park", "京士柏"), (),
           ("Yau Tsim Mong", "油尖旺")),
    _place("aberdeen", ("Aberdeen", "香港仔", "香港仔"), ("Wong Chuk Hang", "黃竹坑", "黄竹坑"), (),
           ("Southern District", "南區", "南区")),
    _place("shau-kei-wan", ("Shau Kei Wan", "筲箕灣", "筲箕湾"),
           ("Shau Kei Wan", "筲箕灣", "筲箕湾"), (),
           ("Eastern District", "東區", "东区")),
    _place("kennedy-town", ("Kennedy Town", "堅尼地城", "坚尼地城"), ("Hong Kong Park", "香港公園", "香港公园"), (),
           ("Central & Western District", "中西區", "中西区")),
    _place("sheung-wan", ("Sheung Wan", "上環", "上环"), ("Hong Kong Park", "香港公園", "香港公园"), (),
           ("Central & Western District", "中西區", "中西区")),
    _place("causeway-bay", ("Causeway Bay", "銅鑼灣", "铜锣湾"), ("Happy Valley", "跑馬地"), (),
           ("Wan Chai", "灣仔")),
    _place("tin-shui-wai", ("Tin Shui Wai", "天水圍", "天水围"), ("Wetland Park", "濕地公園", "湿地公园"), (),
           ("Yuen Long", "元朗")),
    _place("fanling", ("Fanling", "粉嶺", "粉岭"), ("Sheung Shui", "上水"),
           ("Ta Kwu Ling", "打鼓嶺", "打鼓岭"),
           ("North District", "北區", "北区")),
    _place("sheung-shui", ("Sheung Shui", "上水"), ("Sheung Shui", "上水"),
           ("Ta Kwu Ling", "打鼓嶺", "打鼓岭"),
           ("North District", "北區", "北区")),
    _place("lau-fau-shan", ("Lau Fau Shan", "流浮山"), ("Lau Fau Shan", "流浮山"), (), ("Yuen Long", "元朗")),
    _place("cheung-chau", ("Cheung Chau", "長洲", "长洲"), ("Cheung Chau", "長洲", "长洲"), (),
           ("Islands District", "離島區", "离岛区")),
    _place("lamma-island", ("Lamma Island", "南丫島", "南丫岛", "南丫"), ("Wong Chuk Hang", "黃竹坑"), (),
           ("Islands District", "離島區", "离岛区")),
    _place("peng-chau", ("Peng Chau", "坪洲"), ("Peng Chau", "坪洲"), (), ("Islands District", "離島區", "离岛区")),
    _place("po-toi", ("Po Toi", "蒲台"), ("Stanley", "赤柱"), (), ("Southern District", "南區", "南区")),
    _place("sai-kung", ("Sai Kung", "西貢", "西贡"), ("Sai Kung", "西貢", "西贡"), (), ("Sai Kung", "西貢", "西贡")),
    _place("clear-water-bay", ("Clear Water Bay", "清水灣", "清水湾"), ("Clear Water Bay", "清水灣", "清水湾"), (),
           ("Sai Kung", "西貢", "西贡")),
    _place("happy-valley", ("Happy Valley", "跑馬地", "跑马地"), ("Happy Valley", "跑馬地", "跑马地"), (),
           ("Wan Chai", "灣仔")),
    _place("wong-tai-sin", ("Wong Tai Sin", "黃大仙", "黄大仙"), ("Wong Tai Sin", "黃大仙", "黄大仙"), (),
           ("Wong Tai Sin", "黃大仙", "黄大仙"),
           extra_aliases=("Tsz Wan Shan", "慈雲山", "慈云山", "Choi Hung", "彩虹",
                          "Diamond Hill", "鑽石山", "钻石山", "Lok Fu", "樂富", "乐富",
                          "Choi Wan", "彩雲", "彩云")),
    _place("san-po-kong", ("San Po Kong", "新蒲崗", "新蒲岗"), ("Wong Tai Sin", "黃大仙", "黄大仙"), (),
           ("Wong Tai Sin", "黃大仙", "黄大仙")),
    _place("lam-tin", ("Lam Tin", "藍田", "蓝田"), ("Kwun Tong", "觀塘", "观塘"), (), ("Kwun Tong", "觀塘", "观塘")),
    _place("tsim-sha-tsui", ("Tsim Sha Tsui", "尖沙咀"), ("King's Park", "京士柏"), (), ("Yau Tsim Mong", "油尖旺")),
    _place("jordan", ("Jordan", "佐敦"), ("King's Park", "京士柏"), (), ("Yau Tsim Mong", "油尖旺")),
    _place("yau-ma-tei", ("Yau Ma Tei", "油麻地"), ("King's Park", "京士柏"), (), ("Yau Tsim Mong", "油尖旺")),
    _place("sham-shui-po", ("Sham Shui Po", "深水埗"), ("Sham Shui Po", "深水埗"), (), ("Sham Shui Po", "深水埗")),
    _place("cheung-sha-wan", ("Cheung Sha Wan", "長沙灣", "长沙湾"), ("Sham Shui Po", "深水埗"), (),
           ("Sham Shui Po", "深水埗")),
    _place("mei-foo", ("Mei Foo", "美孚"), ("Sham Shui Po", "深水埗"), (), ("Sham Shui Po", "深水埗")),
    _place("lai-king", ("Lai King", "荔景"), ("Tsing Yi", "青衣"), (), ("Kwai Tsing", "葵青")),
    _place("kowloon-tong", ("Kowloon Tong", "九龍塘", "九龙塘"), ("King's Park", "京士柏"), (),
           ("Kowloon City", "九龍城", "九龙城")),
    _place("ho-man-tin", ("Ho Man Tin", "何文田"), ("King's Park", "京士柏"), (),
           ("Kowloon City", "九龍城", "九龙城")),
    _place("hung-hom", ("Hung Hom", "紅磡", "红磡"), ("King's Park", "京士柏"), (),
           ("Kowloon City", "九龍城", "九龙城")),
    _place("to-kwa-wan", ("To Kwa Wan", "土瓜灣", "土瓜湾"), ("Kowloon City", "九龍城", "九龙城"), (),
           ("Kowloon City", "九龍城", "九龙城"),
           extra_aliases=("Ma Tau Wai", "馬頭圍", "马头围")),
    _place("kai-tak", ("Kai Tak", "啟德", "启德"), ("Kai Tak Runway Park", "啟德跑道公園", "启德跑道公园"), (),
           ("Kowloon City", "九龍城", "九龙城")),
    _place("tseung-kwan-o", ("Tseung Kwan O", "將軍澳", "将军澳"), ("Tseung Kwan O", "將軍澳", "将军澳"), (),
           ("Sai Kung", "西貢", "西贡"),
           extra_aliases=("Po Lam", "寶琳", "宝琳", "Hang Hau", "坑口")),
    _place("stanley", ("Stanley", "赤柱"), ("Stanley", "赤柱"), (), ("Southern District", "南區", "南区")),
)

STATION_ALIASES = (
    ("hko-reference", ("Hong Kong Observatory", "天文台", "香港天文台")),
    ("tsuen-wan", ("Tsuen Wan Ho Koon", "荃灣可觀", "荃湾可观")),
    ("tsuen-wan", ("Tsuen Wan Shing Mun Valley", "荃灣城門谷", "荃湾城门谷")),
    ("central", ("Hong Kong Park", "香港公園", "香港公园")),
    ("kowloon", ("King's Park", "京士柏")),
    ("kowloon-city", ("Kowloon City", "九龍城", "九龙城")),
    ("wong-tai-sin", ("Wong Tai Sin", "黃大仙", "黄大仙")),
    ("sham-shui-po", ("Sham Shui Po", "深水埗")),
    ("kwun-tong", ("Kwun Tong", "觀塘", "观塘")),
    ("tuen-mun", ("Tuen Mun", "屯門", "屯门")),
    ("sha-tin", ("Sha Tin", "沙田")),
    ("tai-po", ("Tai Po", "大埔")),
    ("tai-po", ("Tai Mei Tuk", "大美督")),
    ("tsing-yi", ("Tsing Yi", "青衣")),
    ("yuen-long", ("Yuen Long Park", "元朗公園", "元朗公园")),
    ("sai-kung", ("Sai Kung", "西貢", "西贡")),
    ("cheung-chau", ("Cheung Chau", "長洲", "长洲")),
    ("stanley", ("Stanley", "赤柱")),
    ("aberdeen", ("Wong Chuk Hang", "黃竹坑", "黄竹坑")),
    ("shau-kei-wan", ("Shau Kei Wan", "筲箕灣", "筲箕湾")),
    ("yuen-long", ("Yuen Long Park", "元朗公園", "元朗公园")),
    ("yuen-long", ("Wetland Park", "濕地公園", "湿地公园")),
    ("north-district", ("Ta Kwu Ling", "打鼓嶺", "打鼓岭")),
    ("north-district", ("Tai Lung", "大隴", "大陇")),
    ("sheung-shui", ("Sheung Shui", "上水")),
    ("yuen-long", ("Shek Kong", "石崗", "石岗")),
    ("islands", ("Chek Lap Kok", "赤鱲角", "赤腊角")),
    ("islands", ("Ngong Ping", "昂坪")),
    ("islands", ("Waglan Island", "橫瀾島", "横澜岛")),
    ("islands", ("Cheung Chau", "長洲", "长洲")),
    ("islands", ("Peng Chau", "坪洲")),
    ("sai-kung", ("Kau Sai Chau", "滘西洲")),
    ("sai-kung", ("Pak Tam Chung", "北潭涌")),
    ("sha-tin", ("Tate's Cairn", "大老山")),
    ("tsuen-wan", ("Tai Mo Shan", "大帽山")),
    ("hong-kong-island", ("The Peak", "山頂", "山顶")),
    ("kai-tak", ("Kai Tak Runway Park", "啟德跑道公園", "启德跑道公园")),
)

CSV_COLUMNS = {
    "en": {
        "datetime": ("Date time",),
        "station": ("Automatic Weather Station",),
        "temperature": ("Air Temperature(degree Celsius)",),
    },
    "tc": {
        "datetime": ("日期時間",),
        "station": ("自動氣象站",),
        "temperature": ("氣溫（攝氏）", "氣溫(攝氏)"),
    },
    "sc": {
        "datetime": ("日期时间",),
        "station": ("自动气象站", "自動氣象站"),
        "temperature": ("气温（摄氏度）", "气温（摄氏）", "气温(摄氏)"),
    },
}

WEEKDAYS = {
    "monday": 0, "星期一": 0, "週一": 0, "周一": 0,
    "tuesday": 1, "星期二": 1, "週二": 1, "周二": 1,
    "wednesday": 2, "星期三": 2, "週三": 2, "周三": 2,
    "thursday": 3, "星期四": 3, "週四": 3, "周四": 3,
    "friday": 4, "星期五": 4, "週五": 4, "周五": 4,
    "saturday": 5, "星期六": 5, "週六": 5, "周六": 5,
    "sunday": 6, "星期日": 6, "星期天": 6, "週日": 6, "周日": 6,
}


@dataclass
class DatasetResult:
    data: object = None
    fetched_at: str = None
    source_time: str = None
    stale: bool = False
    error: str = None
    cache_error: str = None
    failure_kind: str = "UPSTREAM_UNAVAILABLE"

    @property
    def available(self):
        return self.data is not None

    @property
    def fresh(self):
        return self.available and not self.stale and self.error is None


def now_hkt():
    return datetime.now(HKT)


def parse_datetime(value):
    if not value:
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        raw = str(value).strip()
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            for pattern in ("%Y%m%d%H%M", "%Y%m%d", "%Y-%m-%d %H:%M"):
                try:
                    parsed = datetime.strptime(raw, pattern)
                    break
                except ValueError:
                    parsed = None
            if parsed is None:
                return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=HKT)
    return parsed.astimezone(HKT)


def iso_now():
    return now_hkt().isoformat(timespec="seconds")


def normalize_name(value):
    value = str(value or "").casefold().strip()
    return re.sub(r"[\s\-_'.’(),，。/]+", "", value)


def is_general_region(value):
    return normalize_name(value) in {
        "hk", "hongkong", "hongkonggeneral", "wholehongkong",
        "香港", "全港", "香港全境",
    }


def valid_number(value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def format_number(value):
    number = valid_number(value)
    if number is None:
        return str(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:.1f}"


def cache_dir():
    return os.environ.get(
        "HK_WEATHER_CACHE_DIR",
        os.path.join(os.path.expanduser("~"), ".hk_weather_cache"),
    )


def cache_path(dataset, lang):
    safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", dataset)
    return os.path.join(cache_dir(), f"{safe_name}_{lang}.json")


def extract_source_time(data):
    if isinstance(data, dict):
        for key in ("updateTime", "recordTime", "endTime"):
            value = data.get(key)
            if isinstance(value, str) and parse_datetime(value):
                return value
        for value in data.values():
            found = extract_source_time(value)
            if found:
                return found
    elif isinstance(data, list):
        for item in data:
            found = extract_source_time(item)
            if found:
                return found
    return None


def validate_dataset(data, data_type=None):
    if not isinstance(data, (dict, list)):
        raise ValueError("response must be a JSON object or array")
    if isinstance(data, dict) and "error" in data and len(data) <= 2:
        raise ValueError(str(data.get("error") or "upstream returned an error"))
    if data_type in ("rhrread", "flw", "fnd", "warnsum") and not isinstance(data, dict):
        raise ValueError(f"{data_type} response must be a JSON object")
    if data_type in ("warningInfo", "swt") and not isinstance(data, (dict, list)):
        raise ValueError(f"{data_type} response must be an object or array")
    if data_type == "rhrread":
        if not any(key in data for key in ("temperature", "rainfall", "humidity", "updateTime")):
            raise ValueError("rhrread response has no recognized weather fields")
        for key in ("temperature", "rainfall", "humidity"):
            if key in data and data[key] is not None and not isinstance(data[key], dict):
                raise ValueError(f"rhrread {key} field has an invalid shape")
    if data_type == "flw" and not any(
        key in data for key in ("generalSituation", "forecastDesc", "outlook", "updateTime")
    ):
        raise ValueError("flw response has no recognized forecast fields")
    if data_type == "fnd":
        if "weatherForecast" in data and not isinstance(data["weatherForecast"], list):
            raise ValueError("fnd weatherForecast field must be an array")
        if not any(key in data for key in ("weatherForecast", "generalSituation", "updateTime")):
            raise ValueError("fnd response has no recognized forecast fields")
    if data_type == "swt" and isinstance(data, dict) and "swt" in data and not isinstance(data["swt"], (list, dict)):
        raise ValueError("swt field must be an array or object")


def quarantine_cache(path):
    if not os.path.exists(path):
        return None
    suffix = now_hkt().strftime("%Y%m%d%H%M%S")
    try:
        os.replace(path, f"{path}.corrupt.{suffix}")
        return None
    except OSError as exc:
        return f"could not quarantine corrupt cache: {exc}"


def read_json_cache(path, data_type=None):
    if not os.path.exists(path):
        return None, None, None
    try:
        if os.path.getsize(path) > MAX_RESPONSE_BYTES + 1024:
            raise ValueError("cache exceeds maximum size")
        with open(path, "r", encoding="utf-8") as handle:
            cached = json.load(handle)
        if isinstance(cached, dict) and "data" in cached and "fetchedAt" in cached:
            data = cached["data"]
            fetched_at = cached.get("fetchedAt")
        else:
            data = cached
            fetched_at = datetime.fromtimestamp(os.path.getmtime(path), HKT).isoformat()
        validate_dataset(data, data_type)
        parsed_fetch = parse_datetime(fetched_at)
        if parsed_fetch is None:
            raise ValueError("cache has an invalid fetchedAt timestamp")
        return data, parsed_fetch.isoformat(timespec="seconds"), None
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        quarantine_error = quarantine_cache(path)
        detail = f"ignored corrupt cache: {exc}"
        if quarantine_error:
            detail += f"; {quarantine_error}"
        return None, None, detail


def atomic_write(path, content):
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=directory, delete=False, newline=""
        ) as handle:
            temporary_path = handle.name
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def cached_age_seconds(fetched_at):
    parsed = parse_datetime(fetched_at)
    if parsed is None:
        return None
    return max(0.0, (now_hkt() - parsed).total_seconds())


def source_is_stale(source_time, threshold=MAX_CACHE_AGE_SECONDS):
    observed = parse_datetime(source_time)
    return bool(observed and (now_hkt() - observed).total_seconds() > threshold)


def fetch_json(data_type, lang="tc", force_refresh=False):
    path = cache_path(data_type, lang)
    cache_data, cache_fetched_at, cache_error = read_json_cache(path, data_type)
    cache_age = cached_age_seconds(cache_fetched_at) if cache_fetched_at else None
    ttl = DATASET_TTLS.get(data_type, 5 * 60)

    if not force_refresh and cache_data is not None and cache_age is not None and cache_age < ttl:
        source_time = extract_source_time(cache_data)
        return DatasetResult(
            cache_data,
            cache_fetched_at,
            source_time,
            stale=source_is_stale(source_time),
            cache_error=cache_error,
        )

    query = urllib.parse.urlencode({"dataType": data_type, "lang": lang})
    request = urllib.request.Request(
        f"{BASE_URL}?{query}",
        headers={"User-Agent": f"hk-weather-info/{VERSION}"},
    )
    fetch_error = None
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = response.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            raise ValueError("response exceeded maximum size")
        data = json.loads(body.decode("utf-8"))
        validate_dataset(data, data_type)
        fetched_at = iso_now()
        try:
            envelope = {"fetchedAt": fetched_at, "data": data}
            atomic_write(path, json.dumps(envelope, ensure_ascii=False))
        except OSError as exc:
            cache_error = f"could not save cache: {exc}"
        return DatasetResult(
            data=data,
            fetched_at=fetched_at,
            source_time=extract_source_time(data),
            stale=source_is_stale(extract_source_time(data)),
            cache_error=cache_error,
        )
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError,
            UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        fetch_error = str(exc)
        failure_kind = (
            "DATA_INVALID"
            if isinstance(exc, (UnicodeDecodeError, json.JSONDecodeError, ValueError))
            else "UPSTREAM_UNAVAILABLE"
        )

    if cache_data is not None and cache_age is not None and cache_age <= MAX_CACHE_AGE_SECONDS:
        return DatasetResult(
            data=cache_data,
            fetched_at=cache_fetched_at,
            source_time=extract_source_time(cache_data),
            stale=True,
            error=fetch_error,
            cache_error=cache_error,
        )
    if cache_age is not None and cache_age > MAX_CACHE_AGE_SECONDS:
        fetch_error += "; cached data is older than the 30-minute fallback limit"
    return DatasetResult(
        error=fetch_error,
        cache_error=cache_error,
        failure_kind=failure_kind,
    )


def get_csv_columns(headers, lang):
    expected = CSV_COLUMNS[lang]
    normalized_headers = {normalize_name(key): key for key in headers if key}
    result = {}
    for column, candidates in expected.items():
        match = next(
            (normalized_headers.get(normalize_name(candidate)) for candidate in candidates
             if normalized_headers.get(normalize_name(candidate))),
            None,
        )
        if match is None:
            token_groups = {
                "datetime": ("datetime", "日期時間", "日期时间"),
                "station": ("automaticweatherstation", "自動氣象站", "自动气象站", "氣象站"),
                "temperature": ("airtemperature", "氣溫", "气温"),
            }
            match = next(
                (key for key in headers if key and any(
                    normalize_name(token) in normalize_name(key)
                    for token in token_groups[column]
                )),
                None,
            )
        if match is None:
            raise ValueError(f"CSV is missing the {column} column")
        result[column] = match
    if len(set(result.values())) != 3:
        raise ValueError("CSV column detection selected a column more than once")
    return result


def parse_temperature_csv(content, lang):
    content = content.lstrip("\ufeff")
    if not content.strip():
        raise ValueError("empty CSV response")
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")
    columns = get_csv_columns(reader.fieldnames, lang)
    rows = []
    excluded = 0
    for row in reader:
        station = (row.get(columns["station"]) or "").strip()
        temperature = valid_number(row.get(columns["temperature"]))
        observed_at = parse_datetime(row.get(columns["datetime"]))
        if not station or temperature is None or observed_at is None:
            excluded += 1
            continue
        rows.append({
            "station": station,
            "temperature": temperature,
            "observedAt": observed_at.isoformat(timespec="minutes"),
        })
    if not rows:
        raise ValueError("CSV contains no valid station observations")
    return rows, excluded


def fetch_temperature_csv(lang, force_refresh=False):
    path = cache_path("1min_temperature", lang)
    cached_content = None
    cached_fetched_at = None
    cache_error = None
    if os.path.exists(path):
        try:
            if os.path.getsize(path) > MAX_RESPONSE_BYTES + 1024:
                raise ValueError("CSV cache exceeds maximum size")
            with open(path, "r", encoding="utf-8") as handle:
                envelope = json.load(handle)
            if not isinstance(envelope, dict) or not isinstance(envelope.get("content"), str):
                raise ValueError("invalid CSV cache envelope")
            cached_content = envelope["content"]
            cached_fetched_at = parse_datetime(envelope.get("fetchedAt"))
            if cached_fetched_at is None:
                raise ValueError("invalid CSV cache fetchedAt")
            cached_fetched_at = cached_fetched_at.isoformat(timespec="seconds")
            parse_temperature_csv(cached_content, lang)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            cache_error = f"ignored corrupt CSV cache: {exc}"
            quarantine_error = quarantine_cache(path)
            if quarantine_error:
                cache_error += f"; {quarantine_error}"
            cached_content = None
            cached_fetched_at = None

    age = cached_age_seconds(cached_fetched_at) if cached_fetched_at else None
    if not force_refresh and cached_content is not None and age is not None and age < DATASET_TTLS["1min_temperature"]:
        rows, excluded = parse_temperature_csv(cached_content, lang)
        source_time = rows[0]["observedAt"]
        return rows, excluded, DatasetResult(
            data=True,
            fetched_at=cached_fetched_at,
            source_time=source_time,
            stale=source_is_stale(source_time, CSV_STALE_AFTER_SECONDS),
            cache_error=cache_error,
        )

    last_error = "CSV download failed"
    failure_kind = "UPSTREAM_UNAVAILABLE"
    request = urllib.request.Request(
        CSV_URLS[lang],
        headers={"User-Agent": f"hk-weather-info/{VERSION}"},
    )
    for attempt in range(CSV_MAX_RETRIES + 1):
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("CSV response exceeded maximum size")
            content = body.decode("utf-8-sig")
            rows, excluded = parse_temperature_csv(content, lang)
            fetched_at = iso_now()
            try:
                atomic_write(
                    path,
                    json.dumps({"fetchedAt": fetched_at, "content": content}, ensure_ascii=False),
                )
            except OSError as exc:
                cache_error = f"could not save CSV cache: {exc}"
            source_time = rows[0]["observedAt"]
            return rows, excluded, DatasetResult(
                data=True,
                fetched_at=fetched_at,
                source_time=source_time,
                stale=source_is_stale(source_time, CSV_STALE_AFTER_SECONDS),
                cache_error=cache_error,
            )
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError,
                UnicodeDecodeError, ValueError, csv.Error) as exc:
            last_error = str(exc)
            failure_kind = (
                "DATA_INVALID"
                if isinstance(exc, (UnicodeDecodeError, ValueError, csv.Error))
                else "UPSTREAM_UNAVAILABLE"
            )
            if attempt < CSV_MAX_RETRIES:
                time.sleep(CSV_RETRY_BASE_SECONDS * (2 ** attempt) + random.uniform(0, 0.1))

    if cached_content is not None and age is not None and age <= MAX_CACHE_AGE_SECONDS:
        rows, excluded = parse_temperature_csv(cached_content, lang)
        return rows, excluded, DatasetResult(
            data=True,
            fetched_at=cached_fetched_at,
            source_time=rows[0]["observedAt"],
            stale=True,
            error=last_error,
            cache_error=cache_error,
        )
    if age is not None and age > MAX_CACHE_AGE_SECONDS:
        last_error += "; cached data is older than the 30-minute fallback limit"
    return [], 0, DatasetResult(
        error=last_error,
        cache_error=cache_error,
        failure_kind=failure_kind,
    )


def _exact_alias_match(query, aliases):
    normalized = normalize_name(query)
    return normalized and any(normalized == normalize_name(alias) for alias in aliases)


def _contains_alias(query, place):
    normalized_query = normalize_name(query)
    normalized_place = normalize_name(place)
    if len(normalized_query) < 2 or not normalized_place:
        return False
    return normalized_query in normalized_place or normalized_place in normalized_query


def resolve_region(region):
    if not region:
        return None, []
    exact = [
        entry for entry in REGION_REGISTRY
        if _exact_alias_match(region, entry["aliases"] + entry["extra_aliases"])
    ]
    if len(exact) == 1:
        return exact[0], []
    station_group = next(
        (group for group in STATION_ALIASES if _exact_alias_match(region, group[1])),
        None,
    )
    if station_group:
        station_region = next(
            (entry for entry in REGION_REGISTRY if entry["id"] == station_group[0]),
            None,
        )
        if station_region:
            return dict(station_region, explicit_station=station_group[1]), []
    if len(normalize_name(region)) < 2:
        return None, []
    candidates = []
    query = normalize_name(region)
    for entry in REGION_REGISTRY:
        if any(query in normalize_name(alias) or normalize_name(alias) in query
               for alias in entry["aliases"] + entry["extra_aliases"]
               if len(normalize_name(alias)) >= 2):
            candidates.append(entry)
    return None, candidates


def _entry_name(entry):
    return str(entry.get("place", "")).strip()


def localized_station_name(names, lang):
    if not names:
        return None
    index = {"en": 0, "tc": 1, "sc": 2}[lang]
    return names[index] if len(names) > index else names[-1]


def _configured_names(region, kind):
    if not region:
        return (), ()
    if kind == "temperature":
        if region.get("explicit_station"):
            return region["explicit_station"], ()
        return region["preferred_temp"], region["alternative_temp"]
    return region["preferred_rain"], region["alternative_rain"]


def match_region_entries(entries, region_query, lang, kind="temperature", region=None):
    entries = [entry for entry in entries if isinstance(entry, dict) and _entry_name(entry)]
    if not region_query or not entries:
        return None, []

    normalized_query = normalize_name(region_query)
    exact_station = next(
        (entry for entry in entries if normalize_name(_entry_name(entry)) == normalized_query),
        None,
    )
    if exact_station:
        alternatives = [
            _entry_name(entry) for entry in entries
            if entry is not exact_station and _contains_alias(region_query, _entry_name(entry))
        ]
        return exact_station, alternatives

    region, _ = resolve_region(region_query) if region is None else (region, [])
    preferred, configured_alternatives = _configured_names(region, kind) if region else ((), ())
    preferred_entry = next(
        (entry for entry in entries if any(
            normalize_name(_entry_name(entry)) == normalize_name(name) for name in preferred
        )),
        None,
    )

    aliases = region["aliases"] + region.get("extra_aliases", ()) if region else (region_query,)
    matches = [
        entry for entry in entries
        if any(_contains_alias(alias, _entry_name(entry)) for alias in aliases)
    ]
    fallback_entries = []
    for alternative in configured_alternatives:
        names = (alternative,) if isinstance(alternative, str) else alternative
        found = next(
            (entry for entry in entries if any(
                normalize_name(_entry_name(entry)) == normalize_name(name) for name in names
            )),
            None,
        )
        if found and found not in fallback_entries:
            fallback_entries.append(found)
    if preferred_entry:
        if preferred_entry not in matches:
            matches.insert(0, preferred_entry)
        else:
            matches.remove(preferred_entry)
            matches.insert(0, preferred_entry)
    elif not matches:
        matches = [entry for entry in entries if _contains_alias(region_query, _entry_name(entry))]
        if not matches:
            matches = fallback_entries

    if not matches:
        return None, []
    selected = matches[0]
    alternatives = [_entry_name(entry) for entry in matches[1:]]
    for alternative in configured_alternatives:
        names = (alternative,) if isinstance(alternative, str) else alternative
        found = next(
            (entry for entry in entries if any(
                normalize_name(_entry_name(entry)) == normalize_name(name) for name in names
            )),
            None,
        )
        if found and _entry_name(found) != _entry_name(selected) and _entry_name(found) not in alternatives:
            alternatives.append(_entry_name(found))
    return selected, alternatives


def _records(data, key):
    value = data.get(key, []) if isinstance(data, dict) else []
    if isinstance(value, dict):
        value = value.get("data", [])
    return value if isinstance(value, list) else []


def _measurement(record, keys):
    for key in keys:
        if key in record:
            number = valid_number(record.get(key))
            if number is not None:
                return number
    return None


def _localized_icon(icon, lang):
    if isinstance(icon, list):
        icon = icon[0] if icon else None
    try:
        code = int(icon)
    except (TypeError, ValueError):
        return None
    descriptions = ICON_DESCRIPTIONS.get(code)
    return {
        "code": code,
        "description": descriptions[{"en": 0, "tc": 1, "sc": 2}[lang]] if descriptions else LABELS[lang]["icon_unknown"],
    }


def build_current(data, region_query=None, lang="tc", region=None):
    temp_data = _records(data, "temperature")
    rain_data = _records(data, "rainfall")
    temperatures = [
        record for record in temp_data
        if _measurement(record, ("value",)) is not None
    ]
    current = {
        "updateTime": data.get("updateTime"),
        "temperatureRecordTime": (
            data.get("temperature", {}).get("recordTime")
            if isinstance(data.get("temperature"), dict) else None
        ),
        "temperature": {},
        "humidity": None,
        "rainfall": {},
        "uv": [],
        "icon": _localized_icon(data.get("icon"), lang),
        "notes": [],
        "warningMessages": (
            [data["warningMessage"]]
            if isinstance(data.get("warningMessage"), str) and data.get("warningMessage")
            else [item for item in data.get("warningMessage", []) if isinstance(item, str) and item]
            if isinstance(data.get("warningMessage"), list)
            else []
        ),
    }
    if region_query:
        temp_match, temp_alternatives = match_region_entries(
            temperatures, region_query, lang, "temperature", region
        )
        rain_match, rain_alternatives = match_region_entries(
            rain_data, region_query, lang, "rainfall", region
        )
        if temp_match:
            current["temperature"] = {
                "value": _measurement(temp_match, ("value",)),
                "unit": temp_match.get("unit", "C"),
                "station": _entry_name(temp_match),
                "alternatives": temp_alternatives,
            }
        else:
            current["temperature"] = {"unavailable": True}
        if rain_match:
            rain_value = _measurement(rain_match, ("value", "max"))
            current["rainfall"] = {
                "value": rain_value,
                "unit": rain_match.get("unit", "mm"),
                "station": _entry_name(rain_match),
                "alternatives": rain_alternatives,
                "period": {
                    "start": data.get("rainfall", {}).get("startTime") if isinstance(data.get("rainfall"), dict) else None,
                    "end": data.get("rainfall", {}).get("endTime") if isinstance(data.get("rainfall"), dict) else None,
                },
                "missing": rain_value is None,
            }
        else:
            current["rainfall"] = {"unavailable": True}
    else:
        reference_names = ("Hong Kong Observatory", "天文台", "香港天文台")
        reference = next(
            (item for item in temperatures if any(
                normalize_name(item.get("place")) == normalize_name(name) for name in reference_names
            )),
            None,
        )
        if reference:
            current["temperature"]["reference"] = {
                "value": _measurement(reference, ("value",)),
                "unit": reference.get("unit", "C"),
                "station": _entry_name(reference),
            }
        if temperatures:
            minimum = min(temperatures, key=lambda item: _measurement(item, ("value",)))
            maximum = max(temperatures, key=lambda item: _measurement(item, ("value",)))
            current["temperature"]["range"] = {
                "minimum": {"value": _measurement(minimum, ("value",)), "station": _entry_name(minimum)},
                "maximum": {"value": _measurement(maximum, ("value",)), "station": _entry_name(maximum)},
            }
        valid_rain = [
            (record, _measurement(record, ("value", "max")))
            for record in rain_data
        ]
        valid_rain = [(record, value) for record, value in valid_rain if value is not None]
        if valid_rain:
            highest_record, highest_value = max(valid_rain, key=lambda pair: pair[1])
            current["rainfall"] = {
                "highest": {"value": highest_value, "station": _entry_name(highest_record)},
                "zeroCount": sum(1 for _, value in valid_rain if value == 0),
                "stationCount": len(valid_rain),
                "period": {
                    "start": data.get("rainfall", {}).get("startTime") if isinstance(data.get("rainfall"), dict) else None,
                    "end": data.get("rainfall", {}).get("endTime") if isinstance(data.get("rainfall"), dict) else None,
                },
            }

    humidity_data = _records(data, "humidity")
    if humidity_data:
        humidity = humidity_data[0]
        current["humidity"] = {
            "value": _measurement(humidity, ("value",)),
            "unit": "%" if str(humidity.get("unit", "")).lower() == "percent" else humidity.get("unit", "%"),
            "station": humidity.get("place"),
            "recordTime": data.get("humidity", {}).get("recordTime") if isinstance(data.get("humidity"), dict) else None,
        }

    uv_data = data.get("uvindex", {})
    if isinstance(uv_data, dict):
        for record in _records(uv_data, "data"):
            if _measurement(record, ("value",)) is not None:
                current["uv"].append({
                    "value": _measurement(record, ("value",)),
                    "station": record.get("place"),
                    "description": record.get("desc"),
                    "recordDescription": uv_data.get("recordDesc"),
                })

    for key in ("mintempFrom00To09", "rainfallFrom00To12", "tcmessage", "rainstormReminder"):
        value = data.get(key)
        if value:
            current["notes"].append({"type": key, "text": value})
    return current


def _as_text(value):
    if value is None or value == "":
        return None
    if isinstance(value, (str, int, float)):
        return str(value)
    if isinstance(value, list):
        pieces = [_as_text(item) for item in value]
        return "\n".join(piece for piece in pieces if piece)
    return None


def _first_field(obj, names):
    if not isinstance(obj, dict):
        return None
    for name in names:
        value = _as_text(obj.get(name))
        if value:
            return value
    return None


def normalize_warnings(warnsum, warning_info):
    warnings = []
    if isinstance(warnsum, dict):
        for code, value in warnsum.items():
            if not isinstance(value, dict):
                value = {"name": _as_text(value)}
            name = _first_field(value, ("name", "warningName", "warning_name", "title", "warningTitle"))
            item_code = _first_field(value, ("code", "warningCode", "warning_code")) or str(code)
            action = _first_field(value, ("actionCode", "action", "action_code"))
            issue_time = _first_field(value, ("issueTime", "issue_time", "updateTime", "update_time"))
            warnings.append({
                "name": name or item_code,
                "code": item_code,
                "action": action,
                "issueTime": issue_time,
                "details": None,
            })

    detail_entries = []
    if isinstance(warning_info, dict):
        detail_entries = list(warning_info.items())
    elif isinstance(warning_info, list):
        detail_entries = [(None, item) for item in warning_info]
    for warning in warnings:
        for detail_key, details in detail_entries:
            if not isinstance(details, dict):
                continue
            detail_code = _first_field(details, ("code", "warningCode", "warning_code")) or detail_key
            if detail_code and normalize_name(detail_code) == normalize_name(warning["code"]):
                statement = _first_field(
                    details,
                    ("contents", "content", "details", "description", "message", "warningStatement"),
                )
                if statement:
                    warning["details"] = statement
                break
    return warnings


def normalize_special_tips(data):
    tips = data.get("swt", []) if isinstance(data, dict) else data
    if isinstance(tips, dict):
        tips = list(tips.values())
    if not isinstance(tips, list):
        return []
    result = []
    for tip in tips:
        if isinstance(tip, str):
            result.append({"text": tip})
        elif isinstance(tip, dict):
            text = _first_field(tip, ("text", "content", "message", "description", "name", "title"))
            if text:
                result.append({
                    "text": text,
                    "updateTime": _first_field(tip, ("updateTime", "update_time", "issueTime")),
                })
    return result


def build_forecast(flw, fnd, days=1, target_date=None, weekday=None):
    forecasts = fnd.get("weatherForecast", []) if isinstance(fnd, dict) else []
    if not isinstance(forecasts, list):
        forecasts = []
    target = parse_datetime(target_date).date() if target_date else None
    forecast_dates = []
    for entry in forecasts:
        if not isinstance(entry, dict):
            continue
        parsed = parse_datetime(entry.get("forecastDate"))
        if parsed is None:
            continue
        forecast_dates.append(parsed.date())
    if weekday is not None:
        current_date = now_hkt().date()
        available_weekdays = sorted(
            forecast_date for forecast_date in forecast_dates
            if forecast_date >= current_date and forecast_date.weekday() == weekday
        )
        if available_weekdays:
            target = available_weekdays[0]
        else:
            days_ahead = (weekday - current_date.weekday()) % 7
            target = current_date + timedelta(days=days_ahead)
    selected = [
        entry for entry in forecasts
        if isinstance(entry, dict)
        and target
        and parse_datetime(entry.get("forecastDate"))
        and parse_datetime(entry.get("forecastDate")).date() == target
    ]
    if target is None:
        selected = [
            entry for entry in forecasts[:max(1, min(days, 9))]
            if isinstance(entry, dict) and parse_datetime(entry.get("forecastDate"))
        ]
    outside_range = bool(
        target and forecast_dates
        and (target < min(forecast_dates) or target > max(forecast_dates))
    )
    return {
        "generalSituation": (fnd.get("generalSituation") if isinstance(fnd, dict) else None)
            or (flw.get("generalSituation") if isinstance(flw, dict) else None),
        "narrative": {
            key: flw.get(key)
            for key in ("forecastPeriod", "forecastDesc", "outlook", "tcInfo", "fireDangerWarning", "updateTime")
            if isinstance(flw, dict) and flw.get(key)
        },
        "days": [normalize_forecast_day(item) for item in selected],
        "targetDate": target.isoformat() if target else None,
        "unavailable": outside_range,
        "dataUnavailable": bool(target and not selected and not outside_range),
        "updateTime": fnd.get("updateTime") if isinstance(fnd, dict) else None,
    }


def normalize_forecast_day(entry):
    def measure(key):
        item = entry.get(key, {})
        return {"value": item.get("value"), "unit": item.get("unit")} if isinstance(item, dict) else None
    return {
        "date": parse_datetime(entry.get("forecastDate")).date().isoformat(),
        "weekday": entry.get("week"),
        "weather": entry.get("forecastWeather"),
        "wind": entry.get("forecastWind"),
        "maxTemperature": measure("forecastMaxtemp"),
        "minTemperature": measure("forecastMintemp"),
        "maxHumidity": measure("forecastMaxrh"),
        "minHumidity": measure("forecastMinrh"),
        "rainProbability": entry.get("PSR"),
        "icon": entry.get("ForecastIcon"),
    }


def build_one_minute(rows, excluded, region_query=None, lang="tc", region=None, stale=False):
    if not rows:
        return None
    observed_times = [parse_datetime(row.get("observedAt")) for row in rows]
    observed = min((value for value in observed_times if value), default=None)
    age = (now_hkt() - observed).total_seconds() if observed else None
    result = {
        "observedAt": observed.isoformat(timespec="minutes") if observed else None,
        "stale": stale or (age is not None and age > CSV_STALE_AFTER_SECONDS),
        "excludedRows": excluded,
    }
    if region_query:
        entries = [
            {"place": row["station"], "value": row["temperature"], "unit": "C"}
            for row in rows
        ]
        match, alternatives = match_region_entries(
            entries, region_query, lang, "temperature", region
        )
        if not match:
            return {"unavailable": True, "regionNotFound": True, **result}
        result.update({
            "value": match["value"],
            "station": match["place"],
            "alternatives": alternatives,
            "count": 1,
        })
        return result
    values = [row["temperature"] for row in rows]
    result.update({
        "mean": round(sum(values) / len(values), 1),
        "minimum": min(values),
        "maximum": max(values),
        "count": len(values),
    })
    return result


def _render_time(value):
    parsed = parse_datetime(value)
    return parsed.strftime("%Y-%m-%d %H:%M HKT") if parsed else str(value)


def render_warning_section(result, lang):
    labels = LABELS[lang]
    warnings = result.get("warnings", [])
    availability = result.get("warningAvailability")
    lines = [f"⚠️ {labels['warnings']}"]
    if availability == "unavailable":
        lines.append(labels["warnings_unavailable"])
    elif availability == "stale":
        lines.append(labels["warnings_stale"])
    elif not warnings:
        lines.append(labels["no_warnings"])
    else:
        for item in warnings:
            name = item.get("name") or item.get("code") or labels["active_warnings"]
            code = item.get("code")
            action = item.get("action")
            issue_time = item.get("issueTime")
            suffix = []
            if code:
                suffix.append(f"({code})")
            if action:
                suffix.append(action)
            if issue_time:
                suffix.append(_render_time(issue_time))
            lines.append(f"- {name} {' '.join(suffix)}".rstrip())
            detail = item.get("details")
            if detail and (result.get("includeWarningDetails") or len(detail) <= 180):
                lines.append(f"  {detail}")
    tips = result.get("specialWeatherTips", [])
    if tips:
        lines.append(f"{labels['special_tips']}:")
        for tip in tips:
            update_time = f" ({_render_time(tip['updateTime'])})" if tip.get("updateTime") else ""
            lines.append(f"- {tip['text']}{update_time}")
    elif result.get("specialTipAvailability") == "none":
        lines.append(f"{labels['special_tips']}: {labels['no_tips']}")
    elif result.get("specialTipAvailability") == "stale":
        lines.append(f"{labels['special_tips']}: {labels['tips_stale']}")
    elif result.get("specialTipAvailability") == "unavailable":
        lines.append(f"{labels['special_tips']}: {labels['tips_unavailable']}")
    return lines


def render_current(current, lang, region_query=None):
    labels = LABELS[lang]
    lines = [f"🌡️ {labels['current']}"]
    temperature = current.get("temperature", {})
    if region_query:
        if temperature.get("value") is not None:
            lines.append(
                f"{labels['temperature']}: {format_number(temperature['value'])}°{temperature.get('unit', 'C')} "
                f"({labels['station']}: {temperature.get('station')})"
            )
            if current.get("temperatureRecordTime"):
                lines.append(
                    f"{labels['recorded']}: {_render_time(current['temperatureRecordTime'])}"
                )
            if temperature.get("alternatives"):
                lines.append(f"{labels['alternatives']}: {', '.join(temperature['alternatives'])}")
        else:
            lines.append(f"{labels['temperature']}: {labels['not_available']}")
    else:
        reference = temperature.get("reference")
        if reference:
            lines.append(
                f"{labels['reference_temperature']}: {format_number(reference['value'])}°{reference.get('unit', 'C')} "
                f"({reference['station']})"
            )
            if current.get("temperatureRecordTime"):
                lines.append(
                    f"{labels['recorded']}: {_render_time(current['temperatureRecordTime'])}"
                )
        temp_range = temperature.get("range")
        if temp_range:
            low, high = temp_range["minimum"], temp_range["maximum"]
            lines.append(
                f"{labels['temperature_range']}: {labels['minimum']} {format_number(low['value'])}°C ({low['station']}), "
                f"{labels['maximum']} {format_number(high['value'])}°C ({high['station']})"
            )
    humidity = current.get("humidity")
    if humidity and humidity.get("value") is not None:
        text = f"{labels['humidity']}: {format_number(humidity['value'])}{humidity.get('unit', '%')}"
        if humidity.get("station"):
            text += f" ({humidity['station']})"
        if humidity.get("recordTime"):
            text += f" — {labels['recorded']}: {_render_time(humidity['recordTime'])}"
        if region_query:
            text += f" {labels['territory_reference']}"
        lines.append(text)
    rainfall = current.get("rainfall", {})
    if region_query:
        if rainfall.get("unavailable"):
            lines.append(f"{labels['rainfall']}: {labels['not_available']}")
        elif rainfall.get("missing"):
            lines.append(f"{labels['rainfall']} ({rainfall.get('station')}): {labels['not_available']}")
        elif rainfall.get("value") is not None:
            lines.append(
                f"{labels['rainfall']}: {format_number(rainfall['value'])} {rainfall.get('unit', 'mm')} "
                f"({rainfall.get('station')})"
            )
            period = rainfall.get("period", {})
            if period.get("start") and period.get("end"):
                lines.append(
                    f"{labels['rainfall_period']}: {_render_time(period['start'])} – {_render_time(period['end'])}"
                )
            if rainfall.get("alternatives"):
                lines.append(f"{labels['alternatives']}: {', '.join(rainfall['alternatives'])}")
    elif rainfall.get("highest"):
        highest = rainfall["highest"]
        lines.append(
            f"{labels['rainfall_highest']}: {format_number(highest['value'])} mm ({highest['station']}); "
            f"{rainfall['zeroCount']} {labels['rainfall_zero']}"
        )
        period = rainfall.get("period", {})
        if period.get("start") and period.get("end"):
            lines.append(
                f"{labels['rainfall_period']}: {_render_time(period['start'])} – {_render_time(period['end'])}"
            )
    for uv in current.get("uv", []):
        description = f" ({uv['description']})" if uv.get("description") else ""
        territory_note = f" {labels['territory_reference']}" if region_query else ""
        lines.append(
            f"{labels['uv']}: {format_number(uv['value'])}{description} "
            f"({uv.get('station') or ''}){territory_note}"
        )
        if uv.get("recordDescription"):
            lines.append(uv["recordDescription"])
    icon = current.get("icon")
    if icon and icon.get("description"):
        lines.append(f"{labels['weather']}: {icon['description']}")
    if current.get("updateTime"):
        lines.append(f"{labels['updated']}: {_render_time(current['updateTime'])}")
    note_labels = {
        "mintempFrom00To09": labels["minimum_temp_note"],
        "rainfallFrom00To12": labels["daily_rain_note"],
        "tcmessage": labels["cyclone_info"],
        "rainstormReminder": labels["rainstorm_reminder"],
    }
    for note in current.get("notes", []):
        lines.append(f"{note_labels.get(note['type'], labels['weather'])}: {note['text']}")
    return lines


def render_forecast(forecast, lang):
    labels = LABELS[lang]
    lines = [f"📅 {labels['forecast']}"]
    if forecast.get("dataUnavailable"):
        lines.append(labels["forecast_data_unavailable"])
        return lines
    if forecast.get("unavailable"):
        lines.append(labels["forecast_unavailable"])
        return lines
    if forecast.get("generalSituation"):
        lines.append(f"{labels['general_situation']}: {forecast['generalSituation']}")
    narrative = forecast.get("narrative", {})
    if narrative.get("forecastDesc"):
        lines.append(f"{labels['forecast_description']}: {narrative['forecastDesc']}")
    if narrative.get("outlook"):
        lines.append(f"{labels['outlook']}: {narrative['outlook']}")
    if narrative.get("tcInfo"):
        lines.append(narrative["tcInfo"])
    if narrative.get("fireDangerWarning"):
        lines.append(narrative["fireDangerWarning"])
    for item in forecast.get("days", []):
        lines.append(f"\n{item.get('weekday', '')} {item['date']}: {item.get('weather') or ''}")
        if item.get("minTemperature") and item.get("maxTemperature"):
            lines.append(
                f"  {labels['min_temp']}: {item['minTemperature']['value']}°C; "
                f"{labels['max_temp']}: {item['maxTemperature']['value']}°C"
            )
        if item.get("minHumidity") and item.get("maxHumidity"):
            lines.append(
                f"  {labels['min_humidity']}: {item['minHumidity']['value']}%; "
                f"{labels['max_humidity']}: {item['maxHumidity']['value']}%"
            )
        if item.get("wind"):
            lines.append(f"  {labels['wind']}: {item['wind']}")
        if item.get("rainProbability"):
            lines.append(f"  {labels['rain_chance']}: {item['rainProbability']}")
    if forecast.get("updateTime"):
        lines.append(f"{labels['updated']}: {_render_time(forecast['updateTime'])}")
    return lines


def render_one_minute(value, lang):
    if not value:
        return []
    labels = LABELS[lang]
    if value.get("unavailable"):
        return []
    observed = f" — {labels['recorded']}: {_render_time(value['observedAt'])}" if value.get("observedAt") else ""
    if "mean" in value:
        text = (
            f"🕒 {labels['one_minute_mean']}: {format_number(value['mean'])}°C "
            f"({value['count']} {labels['stations_used']}; "
            f"{labels['minimum']} {format_number(value['minimum'])}°C, "
            f"{labels['maximum']} {format_number(value['maximum'])}°C)"
        )
    else:
        text = f"🕒 {labels['temperature']}: {format_number(value['value'])}°C ({value['station']})"
        if value.get("alternatives"):
            text += f"; {labels['alternatives']}: {', '.join(value['alternatives'])}"
    if value.get("stale"):
        text += f" — {labels['stale']}"
    text += observed
    if value.get("excludedRows"):
        text += f" — {value['excludedRows']} {labels['row_exclusions']}"
    return [text]


def render_result(result):
    lang = result["lang"]
    labels = LABELS[lang]
    lines = [f"🇭🇰 {labels['title']}"]
    region = result.get("region", {})
    region_name = region.get("query") or labels["general_hk"]
    lines.append(f"{labels['region']}: {region_name}")
    if result.get("status") in ("REGION_NOT_FOUND", "AMBIGUOUS_REGION"):
        key = "region_not_found" if result["status"] == "REGION_NOT_FOUND" else "ambiguous"
        lines.append(labels[key])
        for candidate in region.get("candidates", []):
            lines.append(f"- {candidate}")
        return "\n".join(lines)
    if result.get("status") == "PARTIAL_FAILURE":
        lines.append(labels["partial"])
    elif result.get("status") in ("UPSTREAM_UNAVAILABLE", "DATA_INVALID"):
        lines.append(labels["unavailable"])

    dataset_values = result.get("datasets", {}).values()
    if any(item.get("stale") for item in dataset_values):
        lines.append(labels["stale"])
    if result.get("warningsRequested"):
        lines.extend(render_warning_section(result, lang))
    if result.get("current"):
        lines.extend(render_current(result["current"], lang, region.get("query")))
    if result.get("forecast"):
        lines.extend(render_forecast(result["forecast"], lang))
    lines.extend(render_one_minute(result.get("oneMinuteTemperature"), lang))
    for error in result.get("errors", []):
        if error.get("message"):
            if error.get("type") == "regional_measurement":
                lines.append(labels["regional_measurement_unavailable"])
                continue
            if error.get("type") == "regional_station":
                lines.append(labels["regional_station_unavailable"])
                continue
            dataset = error.get("dataset", "")
            dataset_label = {
                "rhrread": labels["dataset_current"],
                "flw": labels["dataset_forecast"],
                "fnd": labels["dataset_forecast9"],
                "warnsum": labels["dataset_warnings"],
                "warningInfo": labels["dataset_warning_details"],
                "swt": labels["dataset_tips"],
                "1min_temperature": labels["dataset_temperature"],
            }.get(dataset, labels["dataset_other"])
            if error["message"].startswith(("could not save", "ignored corrupt", "could not quarantine")):
                lines.append(f"{labels['cache_issue']}: {dataset_label}")
            else:
                lines.append(f"{labels['unavailable']}: {dataset_label}")
    return "\n".join(lines)


def select_region(region_query, source_data, lang):
    if not region_query:
        return {"query": None, "resolution": "general"}, None
    region, candidates = resolve_region(region_query)
    if region:
        preferred_names = region.get("explicit_station") or region["preferred_temp"]
        return {
            "query": region_query,
            "matchedPlace": localized_station_name(region["display_names"], lang),
            "matchedStation": localized_station_name(preferred_names, lang) if region.get("explicit_station") else None,
            "resolution": "matched",
            "preferredTemperatureStation": localized_station_name(preferred_names, lang),
        }, region

    normalized = normalize_name(region_query)
    all_entries = []
    for payload in source_data:
        if isinstance(payload, dict):
            all_entries.extend(_records(payload, "temperature"))
            all_entries.extend(_records(payload, "rainfall"))
    exact = next((entry for entry in all_entries
                  if normalize_name(_entry_name(entry)) == normalized), None)
    if exact:
        return {
            "query": region_query,
            "matchedPlace": _entry_name(exact),
            "resolution": "matched",
            "explicitStation": True,
        }, None

    if candidates:
        names = [localized_station_name(entry["aliases"], lang) for entry in candidates]
        if len(candidates) > 1:
            return {
                "query": region_query,
                "resolution": "ambiguous",
                "candidates": list(dict.fromkeys(names)),
            }, None
        return {
            "query": region_query,
            "matchedPlace": candidates[0]["aliases"][0],
            "resolution": "matched",
        }, candidates[0]

    near = sorted({
        _entry_name(entry)
        for entry in all_entries
        if _contains_alias(region_query, _entry_name(entry))
    })
    if near:
        return {
            "query": region_query,
            "resolution": "ambiguous",
            "candidates": near[:8],
        }, None
    return {"query": region_query, "resolution": "not_found"}, None


def _dataset_json(result):
    return {
        "available": result.available,
        "stale": result.stale,
        "fetchedAt": result.fetched_at,
        "sourceTime": result.source_time,
        "error": result.error,
        "cacheError": result.cache_error,
    }


def build_result(args):
    lang = args.lang
    region_query = None if is_general_region(args.region) else args.region
    result = {
        "status": "OK",
        "lang": lang,
        "region": {"query": region_query, "resolution": "general" if not region_query else "pending"},
        "checkedAt": iso_now(),
        "source": "Hong Kong Observatory OpenData",
        "datasets": {},
        "current": None,
        "forecast": None,
        "forecast9": [],
        "warningsRequested": args.action in ("warnings", "all"),
        "warnings": [],
        "warningAvailability": None,
        "specialWeatherTips": [],
        "specialTipAvailability": None,
        "includeWarningDetails": args.details,
        "oneMinuteTemperature": None,
        "errors": [],
    }
    requested = set()
    if args.action in ("current", "all"):
        requested.add("rhrread")
    if args.action in ("forecast", "forecast9", "all"):
        requested.update(("flw", "fnd"))
    if args.action in ("warnings", "all"):
        requested.update(("warnsum", "swt"))

    fetched = {
        dataset: fetch_json(dataset, lang, args.force_refresh)
        for dataset in sorted(requested)
    }
    source_data = [
        fetched["rhrread"].data
    ] if fetched.get("rhrread") and fetched["rhrread"].available else []
    if not region_query:
        region_result, region_entry = {"query": None, "resolution": "general"}, None
    elif args.action not in ("current", "all"):
        region_result, region_entry = {
            "query": region_query,
            "resolution": "territory-wide-context",
        }, None
    elif not source_data:
        region_result, region_entry = {
            "query": region_query,
            "resolution": "pending",
        }, None
    else:
        region_result, region_entry = select_region(region_query, source_data, lang)
    result["region"] = region_result
    if region_query and region_result["resolution"] == "not_found":
        result["status"] = "REGION_NOT_FOUND"
        return result
    if region_query and region_result["resolution"] == "ambiguous":
        result["status"] = "AMBIGUOUS_REGION"
        return result

    for name, item in fetched.items():
        result["datasets"][name] = _dataset_json(item)
        if item.cache_error:
            result["errors"].append({"dataset": name, "message": item.cache_error})
        if item.error:
            result["errors"].append({"dataset": name, "message": item.error})

    if "rhrread" in fetched and fetched["rhrread"].available:
        result["current"] = build_current(
            fetched["rhrread"].data, region_query, lang, region_entry
        )
        if region_query and region_result.get("resolution") == "matched":
            temperature = result["current"].get("temperature", {})
            rainfall = result["current"].get("rainfall", {})
            if temperature.get("station"):
                result["region"]["temperatureStation"] = temperature["station"]
                result["region"]["temperatureAlternatives"] = temperature.get("alternatives", [])
            if rainfall.get("station"):
                result["region"]["rainfallStation"] = rainfall["station"]
                result["region"]["rainfallAlternatives"] = rainfall.get("alternatives", [])
        current_messages = result["current"].get("warningMessages", [])
        if current_messages:
            if not result["warnings"]:
                result["warnings"] = [
                    {"name": message, "code": None, "action": None, "issueTime": None, "details": None}
                    for message in current_messages
                ]
                if args.action == "current":
                    result["warningsRequested"] = True
                result["warningAvailability"] = "active"

    if "flw" in fetched and "fnd" in fetched:
        flw = fetched["flw"].data if fetched["flw"].available else {}
        fnd = fetched["fnd"].data if fetched["fnd"].available else {}
        result["forecast"] = build_forecast(
            flw or {}, fnd or {}, args.days, args.date, args.weekday
        )
        result["forecast9"] = result["forecast"]["days"] if args.action == "forecast9" else []

    extra_results = []
    warning_details_failed = False
    if "warnsum" in fetched and "swt" in fetched:
        warnsum = fetched["warnsum"]
        swt = fetched["swt"]
        result["warningAvailability"] = (
            "unavailable" if not warnsum.available else
            "stale" if warnsum.stale and isinstance(warnsum.data, dict) and not warnsum.data else
            "active" if isinstance(warnsum.data, dict) and bool(warnsum.data) else "none"
        )
        result["specialTipAvailability"] = (
            "unavailable" if not swt.available else
            "stale" if swt.stale and not normalize_special_tips(swt.data) else
            "active" if normalize_special_tips(swt.data) else "none"
        )
        if warnsum.available and isinstance(warnsum.data, dict) and warnsum.data:
            warning_details = fetch_json("warningInfo", lang, args.force_refresh)
            result["datasets"]["warningInfo"] = _dataset_json(warning_details)
            if warning_details.error:
                result["errors"].append({"dataset": "warningInfo", "message": warning_details.error})
                warning_details_failed = not warning_details.available
            extra_results.append(warning_details)
            result["warnings"] = normalize_warnings(
                warnsum.data,
                warning_details.data if warning_details.available else {},
            )
        result["specialWeatherTips"] = normalize_special_tips(swt.data) if swt.available else []

    needs_csv = args.action in ("current", "all")
    regional_data_missing = False
    if needs_csv:
        rows, excluded, csv_result = fetch_temperature_csv(lang, args.force_refresh)
        result["datasets"]["1min_temperature"] = _dataset_json(csv_result)
        if csv_result.error:
            result["errors"].append({"dataset": "1min_temperature", "message": csv_result.error})
        result["oneMinuteTemperature"] = build_one_minute(
            rows, excluded, region_query, lang, region_entry, csv_result.stale
        ) if rows else None
        if result["oneMinuteTemperature"] and result["oneMinuteTemperature"].get("stale"):
            csv_result.stale = True
            result["datasets"]["1min_temperature"]["stale"] = True
        if result["oneMinuteTemperature"] and result["oneMinuteTemperature"].get("regionNotFound"):
            result["oneMinuteTemperature"] = None
            regional_data_missing = True
            result["errors"].append({
                "dataset": "1min_temperature",
                "type": "regional_station",
                "message": "no 1-minute station matched the requested region",
            })
    if region_query and result.get("current"):
        if (
            result["current"].get("temperature", {}).get("unavailable")
            or result["current"].get("rainfall", {}).get("unavailable")
        ):
            regional_data_missing = True
            result["errors"].append({
                "dataset": "rhrread",
                "type": "regional_measurement",
                "message": "one or more regional measurements are unavailable",
            })

    requested_results = list(fetched.values()) + extra_results
    if needs_csv:
        requested_results.append(csv_result)
    unavailable_count = sum(not item.available for item in requested_results)
    any_available = any(item.available for item in requested_results)
    has_bad_data = any(
        not item.available and item.failure_kind == "DATA_INVALID"
        for item in requested_results
    )
    if unavailable_count and any_available:
        result["status"] = "PARTIAL_FAILURE"
    elif unavailable_count and not any_available:
        result["status"] = "DATA_INVALID" if has_bad_data else "UPSTREAM_UNAVAILABLE"
    elif any(item.stale for item in requested_results) or warning_details_failed:
        result["status"] = "PARTIAL_FAILURE"
    if regional_data_missing and result["status"] == "OK":
        result["status"] = "PARTIAL_FAILURE"
    return result


def make_parser():
    parser = argparse.ArgumentParser(description="Hong Kong Observatory OpenData weather client")
    parser.add_argument("--region", help="Target region, district, or station")
    parser.add_argument("--lang", choices=LANG_CHOICES, default="tc", help="Output language (default: tc)")
    parser.add_argument(
        "--action",
        choices=("current", "forecast", "forecast9", "warnings", "all"),
        default="all",
        help="Data to retrieve (default: all)",
    )
    parser.add_argument("--days", type=int, default=1, help="Number of forecast days (1-9)")
    parser.add_argument("--date", help="Select a forecast date (YYYY-MM-DD)")
    parser.add_argument("--weekday", help="Select the next forecast occurrence of a weekday")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format")
    parser.add_argument("--details", action="store_true", help="Include full warning statements")
    parser.add_argument("--force-refresh", action="store_true", help="Bypass fresh cache entries")
    return parser


def validate_args(parser, args):
    if not 1 <= args.days <= 9:
        parser.error("--days must be between 1 and 9")
    if args.action == "forecast9":
        args.days = 9
    if args.date and args.weekday:
        parser.error("use either --date or --weekday, not both")
    if args.date:
        parsed = parse_datetime(args.date)
        if parsed is None or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date):
            parser.error("--date must be a valid YYYY-MM-DD date")
    if args.weekday:
        weekday = WEEKDAYS.get(args.weekday.strip().casefold())
        if weekday is None:
            parser.error("--weekday must be a weekday name in English, Traditional Chinese, or Simplified Chinese")
        args.weekday = weekday


def main(argv=None):
    parser = make_parser()
    args = parser.parse_args(argv)
    validate_args(parser, args)
    result = build_result(args)
    result["displayText"] = render_result(result)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["displayText"])
    if result["status"] in ("REGION_NOT_FOUND", "AMBIGUOUS_REGION"):
        return 2
    return 1 if result["status"] in ("UPSTREAM_UNAVAILABLE", "DATA_INVALID") else 0


if __name__ == "__main__":
    sys.exit(main())
