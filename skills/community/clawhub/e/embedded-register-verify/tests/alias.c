void alias_demo(void)
{
    NRF_GPIO->OUT = 1;
    NRF_TWI1->PSELSCL = 3;
}
