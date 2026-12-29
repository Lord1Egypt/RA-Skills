#include <stdint.h>
int check(const unsigned char *sig) {
    if (!ecdsa_verify(sig)) return -1;
    return secp384r1_ecdh_derive(sig); // P-384 secp384r1 ECDSA DS
}
