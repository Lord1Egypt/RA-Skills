# Genre Mapping（Mixkit 配乐分类）

Mixkit 只有按 genre 浏览的页面、没有关键词搜索，所以脚本先把关键词映射到分类，
下载后按标题再过滤一次（英文 token 命中 0 时保留分类结果，绝不返回空）。

| 中文 | 英文 | Mixkit 分类 |
|------|------|-------------|
| 治愈/放松/平静 | healing/acoustic | acoustic |
| 欢快/开心 | happy/pop | pop |
| 民谣/吉他 | folk/acoustic | folk-pop |
| 爵士 | jazz | jazz |
| 氛围/环境 | ambient/chill | ambient |
| 浪漫 | romantic | romantic |
| 活力/动感 | energetic/electronic | electronic |
| 影视感/纪录片 | cinematic | cinematic |
| 悲伤/忧郁 | sad | ambient |
| 说唱 | hip-hop | hip-hop |
| 摇滚 | rock | rock |
| 古典 | classical | classical |
| 中国风/古风 | chinese/gufeng | world |
| 节日 | holiday | holiday |

未匹配到分类时回落到 `acoustic`（不会直接返回空）。