/* E14 覆盖面专项：写 1 到保留位不止「整寄存器直写」一种形态。
   |= / ^= / SET_BIT / WRITE_REG / MODIFY_REG 置位值里的保留位同样必然被写 1，应报 E14；
   清位（&=）、只动已定义位域、SVD 未给任何位域的寄存器都不应报。
   用法：python scripts/verify.py check tests/atomic_ops.c --svd tests/atomic.svd
   合成数据，仅用于回归测试。 */

void atomic_op_cases(void)
{
    CTRL->CR |= 0x00000004;                          /* E14：|= 掩码里的保留位必然被写 1 */

    CTRL->CR ^= 0x00000004;                          /* E14：^= 翻转保留位 */

    CTRL->CR &= ~0x00000004;                         /* 不报：清位，写回值取决于读回值 */

    SET_BIT(CTRL->CR, 0x00000004);                   /* E14：SET_BIT 掩码命中保留位 */

    WRITE_REG(CTRL->CR, 0x00000004);                 /* E14：WRITE_REG 整寄存器写入 */

    MODIFY_REG(CTRL->CR, 0x00000003, 0x00000004);    /* E14：MODIFY_REG 置位值命中保留位 */

    SET_BIT(CTRL->CR, 0x00000001);                   /* 不报：只动已定义位域 */

    WRITE_REG(CTRL->CR, 0x00000003);                 /* 不报：只动已定义位域 */

    CTRL->RAW = 0xFFFFFFFF;                          /* 不报：SVD 未给该寄存器任何位域，不猜 */
}
