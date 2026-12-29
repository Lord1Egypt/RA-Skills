#include <string.h>

/* 随包问题示例：故意保留典型嵌入式 C 风险供观察检出效果。
 * 注意：reviewer.py 发现问题时按 CI 约定返回退出码 1（不是脚本崩溃）。
 */
void copy_name(char *dst, const char *src)
{
    strcpy(dst, src);  /* 无长度校验的字符串拷贝，可能越界 */
}

void blocking_wait(void)
{
    volatile unsigned int delay = 0xFFFFFU;
    while (delay--) {  /* 忙等空转阻塞 */
    }
}
