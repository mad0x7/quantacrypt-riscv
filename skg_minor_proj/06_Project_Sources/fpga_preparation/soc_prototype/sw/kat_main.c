#include "mldsa44.h"
#include "sign_core.h"
#include "board.h"
#include "platform.h"
#include "kat_vector.h"
static uint8_t pk[1312],sk[2560],sig[2420];
static int equal(const uint8_t *a,const uint8_t *b,size_t n) {
  uint32_t d=0;for(size_t i=0;i<n;++i)d|=a[i]^b[i];return d==0;
}
int main(void) {
  size_t length=0;int r=0;
  (void)kat_seed;(void)kat_pk;(void)kat_sk;(void)kat_signature;
  (void)kat_message;(void)kat_context;(void)kat_rnd;
  demo_puts("ACVP mode=");demo_hex32(board_get_mode());demo_puts("\n");
#if KAT_KIND == 0
  r=mldsa44_keypair_from_seed(pk,sk,kat_seed);
  if(r || !equal(pk,kat_pk,sizeof pk) || !equal(sk,kat_sk,sizeof sk)) return 1;
#elif KAT_KIND == 1
  r=(KAT_EXTERNAL ? mldsa44_sign : mldsa44_core_sign)(sig,&length,kat_message,KAT_MESSAGE_LEN,
      kat_context,KAT_CONTEXT_LEN,kat_rnd,kat_sk);
  if(r || length!=sizeof sig || !equal(sig,kat_signature,sizeof sig)) return 1;
#else
  r=(KAT_EXTERNAL ? mldsa44_verify : mldsa44_core_verify)(kat_signature,KAT_SIGNATURE_LEN,
      kat_message,KAT_MESSAGE_LEN,kat_context,KAT_CONTEXT_LEN,kat_pk);
  if((r==0)!=KAT_EXPECT_VALID) return 1;
#endif
  (void)length;(void)pk;(void)sk;(void)sig;(void)equal;
  board_print_ntt_stats();board_print_stack();
  mldsa44_clear(sk,sizeof sk);demo_puts("PASS: ACVP reference case\nALL TESTS PASSED\n");return 0;
}
