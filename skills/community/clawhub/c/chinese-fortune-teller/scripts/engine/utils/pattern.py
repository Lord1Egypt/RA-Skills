seven_kill_time = {
    "甲": "庚", "乙": "辛", "丙": "壬", "丁": "癸", "戊": "甲",
    "己": "乙", "庚": "丙", "辛": "丁", "壬": "戊", "癸": "己",
}
seven_kill_time_message = "五不遇時: 命理學上叫「七殺」，都是忌諱，需要迴避。五不遇時多有不順，百事皆凶。"

lucky_time = {
    "甲": "甲子", "乙": "甲申", "丙": "甲午", "丁": "甲辰", "戊": "甲寅",
    "己": "甲戌", "庚": "甲申", "辛": "甲午", "壬": "甲辰", "癸": "甲寅",
}
lucky_time_message = "天顯時格: 這是伏吟局裡面的特殊情況。就是天子顯現的時辰。凡軍事，工作，經商，出行等吉事均為吉利。"

all_still_pattern_message = "星門俱伏: 不僅九星八門未動，奇儀也全是伏吟格，用事遇此局，宜保持原狀，凡事皆不利於動。"
star_still_pattern = ["天蓬", "天芮", "天衝", "天輔", "天心", "天柱", "天任", "天英"]
star_still_pattern_message = "星伏門不伏: 九星伏吟，奇儀也未動，但八門不伏。可以謀劃並做準備，但要等待天時。"

door_still_pattern = ["休門", "死門", "傷門", "杜門", "開門", "驚門", "生門", "景門"]
door_still_pattern_message = "門伏星不伏: 九星不伏吟，但是八門伏吟。天時有利，但做事之人沒有找到有利的方位和方法。"

all_reverse_pattern_message = "星門俱反: 這是伏反吟格中最凶的格局，天時不利，也欠人和。"
star_reverse_pattern = ["天英", "天任", "天柱", "天心", "天輔", "天衝", "天芮", "天蓬"]
star_reverse_pattern_message = "星反門不反: 表示事情的性質，做事之人的方式方法，都沒有什麼問題，但是天時不利，時機不對。"

door_reverse_pattern = ["景門", "生門", "驚門", "開門", "杜門", "傷門", "死門", "休門"]
door_reverse_pattern_message = "門反星不反: 八門反吟，如果九星伏吟，說明天時未至，再欠人和。如果九星不伏吟，那就只是人的問題。"

heaven_escape = {"door": "生門", "heaven": "丙", "earth": "丁"}
heaven_escape_message = "天遁: 生門加丙丁，主百事興旺發達，可作一切謀為。"

earth_escape = {"door": "開門", "heaven": "乙", "earth": "己"}
earth_escape_message = "地遁: 開門加乙己，宜出門、建房、埋伏、安葬等。"

human_escape = {"door": "休門", "heaven": "丁", "god": "太陰"}
human_escape_message = "人遁: 休門加丁奇和太陰，主百事和集。"

bird_fall = {"丙": "戊"}
bird_fall_message = "鳥跌穴: 丙加戊。進飛得地，龍雲聚會。凡舉事百謀百利。"

dragon_back = {"戊": "丙"}
dragon_back_message = "龍回首: 戊加丙。飛龍在天，回首顧源。凡百事謀為，所向皆宜。"

snake_attack = {"癸": "丁"}
snake_attack_message = "騰蛇妖嬌: 癸加丁，不宜舉事。占卜世事則主反覆無常、有口舌是非。"

rooster_dive = {"丁": "癸"}
rooster_dive_message = "朱雀投江: 丁加癸。此時舉事，主文書牽連、音信沉溺、官司口舌。"

tiger_attack = {"辛": "乙"}
tiger_attack_message = "白虎猖狂: 辛加乙。此時行兵主客兩傷，必有殺戮，也主有被人暗害之憂。"

dragon_escape = {"乙": "辛"}
dragon_escape_message = "青龍逃走: 乙加辛。此時不宜舉兵動眾，有敗亡之禍。亦主當事人與對方互不信任。"

three_warrior_get_door = [
    {"heaven": "丙", "earth": "戊", "door": ["開門", "生門", "休門", "景門", "驚門", "死門", "杜門", "傷門"]},
    {"heaven": "丁", "earth": "壬", "door": ["開門", "生門", "休門", "景門", "驚門", "死門", "杜門", "傷門"]},
    {"heaven": "乙", "earth": "己", "door": ["開門", "生門", "休門"]},
    {"heaven": "乙", "earth": "辛", "door": ["開門", "生門", "休門"]},
    {"heaven": "丙", "earth": "庚", "door": ["開門", "生門", "休門"]},
    {"heaven": "丁", "earth": "癸", "door": ["開門", "生門", "休門"]},
]
three_warrior_get_door_message = "三奇得使: 辦事堪使用，若「六甲遇之」則更好。"

lady_guard_door = [{"earth": "丁", "door": ["開門", "生門", "休門", "景門", "驚門", "死門", "杜門", "傷門"]}]
lady_guard_door_message = "玉女守門: 地盤丁奇恰好逢值使門。號稱凡事皆吉，但適合做陰私之事，或者和合喜事。"

geng_ge = [
    {"heaven": "庚"}, {"earth": "庚"}, {"heaven": "庚", "earth": "戊"},
    {"heaven": "戊", "earth": "庚"}, {"heaven": "庚", "earth": "庚"},
    {"heaven": "庚", "earth": "癸"}, {"heaven": "庚", "earth": "己"},
    {"heaven": "庚", "earth": "壬"}, {"heaven": "庚", "earth": "丙"},
    {"heaven": "丙", "earth": "庚"},
]
geng_ge_message = [
    "庚格: 宜固守，占卜時主阻隔。",
    "飛干格: 防備被暗算，即防備白虎傷人之力。",
    "伏宮格: 戰鬥不利為主，凡事不宜。",
    "飛宮格: 主客皆不利，宜堅壁固守。",
    "天乙太白格: 戰火已燒至境內，大凶。",
    "大格: 百事兇，求人不在，經商破財。",
    "刑格: 主官司受刑，經商破財，出行患病。",
    "小格: 遠行失迷道路，求謀破財得病。",
    "太白入熒惑: 庚加丙，防賊來。",
    "熒惑入太白: 丙加庚，不可入敵境求戰。",
]

guai_ge = [{"heaven": "丙"}, {"heaven": "丙", "god": "值符"}, {"earth": "丙", "god": "值符"}]
guai_ge_message = [
    "悖格: 發生下欺上、下謀上。占卜時主意外。",
    "符悖: 主意外，事情出現變故，但並不意味著做不成。",
    "飛悖: 主意外，事情出現變故，但並不意味著做不成。",
]

sky_net_four_bad = [{"heaven": "癸", "earth": "癸", "grid_name": ["震", "巽", "乾", "兑", "艮", "离"]}]
sky_net_four_bad_message = "天網四張: 癸加癸。犯之者，如入網中，幽暗難出。"

sky_net_four_good = [{"heaven": "癸", "earth": "癸", "grid_name": ["乾", "兑", "艮", "离"], "star_attribute_status": ["旺", "相"], "door_attribute_status": ["旺", "相"]}]
sky_net_four_good_message = "天網四張-吉格: 高網任東西為貴格，可為上流社會富貴人物。"

heaven_in_tomb = [
    {"heaven": ["甲", "癸"], "grid_name": "坤"}, {"heaven": ["申", "壬"], "grid_name": "巽"},
    {"heaven": ["丁", "己", "庚"], "grid_name": "艮"}, {"heaven": ["乙", "丙", "戊"], "grid_name": "乾"},
]
heaven_in_tomb_message = "三奇入墓: 謀為阻滯不通，吉事不吉，凶事更兇。"
heaven_in_tomb_solution = "甲、癸入墓以丑化之；辛、壬入墓以戍化之；丁、己、庚入墓以未化之；乙、丙、戊入墓以辰化之。"

tiger_attack_in_grid = [{"heaven": "庚", "god": "白虎"}, {"earth": "庚", "god": "白虎"}]
tiger_attack_in_grid_message = "庚虎: 此時百事不宜，謀為不利。"
tiger_attack_in_grid_solution = "遇庚虎，以「乙」化之，可放彎曲的植物。"

six_slaughter = [
    {"heaven": ["己"], "grid_name": "坤"}, {"heaven": ["戊"], "grid_name": "震"},
    {"heaven": ["壬", "癸"], "grid_name": "巽"}, {"heaven": ["庚"], "grid_name": "艮"},
    {"heaven": ["辛"], "grid_name": "离"},
]
six_slaughter_message = "六儀擊刑: 極凶，出外必有大災難，多與疾病、刑傷有關。"
six_slaughter_solution = "壬擊刑以丁酉化之；癸擊刑以戊亥化之；戊擊刑以癸丑化之；己擊刑以甲卯化之；庚擊刑以乙巳化之；辛擊刑以丙未化之。"

door_attack = [
    {"door": ["死門", "生門"], "grid_name": "坎"}, {"door": ["傷門", "杜門"], "grid_name": "坤"},
    {"door": ["開門", "驚門"], "grid_name": "震"}, {"door": ["開門", "驚門"], "grid_name": "巽"},
    {"door": ["景門"], "grid_name": "乾"}, {"door": ["景門"], "grid_name": "兌"},
    {"door": ["傷門", "杜門"], "grid_name": "艮"}, {"door": ["休門"], "grid_name": "离"},
]
door_attack_message = "門迫: 門克宮叫門迫，外在能量壓迫。起內鬨、內鬥、窩裡反。"
door_attack_solution = "死門被克以巳化之；傷門被克以戍化之；開門被克以寅化之；景門被克以未化之；休門被克以丑化之；杜門被克以申化之；驚門被克以辰化之；生門被克以亥化之；"
