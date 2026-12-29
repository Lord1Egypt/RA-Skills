/* 位域原子性专项样例：验证 E14 / E15 / E16。
   用法：python scripts/verify.py check tests/atomic.c --svd tests/atomic.svd
   合成数据，仅用于回归测试。 */

void atomic_cases(void)
{
    /* E14：整寄存器直写把保留位（bit2-31）写成 1 —— 应报 E14 */
    CTRL->CR = 0x00000004;

    /* 不报：只写已定义位域，保留位保持 0 */
    CTRL->CR = 0x00000003;

    /* 不报：写 0 到保留位是常规清零做法 */
    CTRL->CR = 0x00000000;

    /* E15：DATA 与 DATA_W 同偏移，写 DATA_W 会报别名风险 —— 应报 E15 */
    ALIAS->DATA_W = 0x000000AB;

    /* E16：对读即清零寄存器做读改写 —— 应报 E16 */
    IRQ->SR |= 0x00000001;

    /* 不报：读即清零寄存器直接赋值（不读回） */
    IRQ->SR = 0x00000001;

    /* 不报：普通读写寄存器的读改写（对照组，证明 E16 不误报） */
    IRQ->CR |= 0x00000001;
}
