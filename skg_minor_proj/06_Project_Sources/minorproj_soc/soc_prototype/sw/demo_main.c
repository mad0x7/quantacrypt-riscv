#include "mldsa44.h"
#include "platform.h"
#include "board.h"
#include "demo_vectors.h"
static uint8_t pk[1312], sk[2560], sig[2420], seed[32], rnd[32];
static uint8_t message[] = "Ibex ML-DSA-44 software baseline: firmware image v1";
static const uint8_t context[] = "minor-project";
static int32_t polynomial[256], software[256];
static int equal(const uint8_t *a, const uint8_t *b, size_t n) {
  uint32_t diff = 0;
  for (size_t i = 0; i < n; ++i) diff |= a[i]^b[i];
  return diff == 0;
}
static void bench(const char *op, uint64_t cycles) {
  demo_puts("BENCH mode="); demo_hex32(board_get_mode());
  demo_puts(" op="); demo_puts(op); demo_puts(" cycles=");demo_hex64(cycles);demo_puts("\n");
}
static int fail(const char *why) {
  demo_puts("FAIL: ");demo_puts(why);demo_puts("\n");mldsa44_clear(sk,sizeof sk);return 1;
}
static int microbench(void) {
  for (int inverse = 0; inverse <= 1; ++inverse) {
    for (unsigned i = 0; i < 256; ++i) polynomial[i] = software[i] = (int32_t)(i*12345)-9999;
    uint64_t begin = demo_cycles();
    if (inverse) board_sw_invntt(software); else board_sw_ntt(software);
    uint64_t end = demo_cycles();
    bench(inverse ? "intt_software" : "ntt_software",end-begin);
    begin=demo_cycles(); board_transform(polynomial,inverse);end=demo_cycles();
    bench(inverse ? "intt_offload_total" : "ntt_offload_total",end-begin);
    for (unsigned i = 0; i < 256; ++i)
      if (board_canonical(polynomial[i]) != board_canonical(software[i]))
        return fail("microbenchmark numerical mismatch");
  }
  demo_puts("PASS: independent forward/inverse software comparison\n");
  return 0;
}
static int run_demo(void) {
  size_t length;
  uint64_t begin,end;
  demo_puts("MODE ");demo_hex32(board_get_mode());demo_puts("\n");
  board_reset_ntt_stats();
  for (unsigned i=0;i<32;++i) { seed[i]=(uint8_t)i;rnd[i]=(uint8_t)(0xa0+i); }
  begin=demo_cycles();int r=mldsa44_keypair_from_seed(pk,sk,seed);end=demo_cycles();
  bench("keygen",end-begin);
  if (r || !equal(pk,expected_pk,sizeof pk) || !equal(sk,expected_sk,sizeof sk))
    return fail("keygen reference bytes");
  demo_puts("PASS: keygen reference bytes\n");
  /* Repeated identical test inputs expose runtime variation without UART in intervals. */
  for (unsigned repeat=0;repeat<3;++repeat) {
    begin=demo_cycles();
    r=mldsa44_sign(sig,&length,message,sizeof message-1,context,sizeof context-1,rnd,sk);
    end=demo_cycles();bench("sign",end-begin);
    if (r || length!=sizeof sig || !equal(sig,expected_signature,sizeof sig))
      return fail("signature reference bytes");
  }
  demo_puts("PASS: signature reference bytes (3 runs)\n");
  begin=demo_cycles();
  r=mldsa44_verify(sig,sizeof sig,message,sizeof message-1,context,sizeof context-1,pk);
  end=demo_cycles();bench("verify",end-begin);
  if (r) return fail("valid signature rejected");
  demo_puts("PASS: valid signature accepted\n");
  message[0]^=1;
  r=mldsa44_verify(sig,sizeof sig,message,sizeof message-1,context,sizeof context-1,pk);
  message[0]^=1;
  if (!r) return fail("modified message accepted");
  sig[0]^=1;
  r=mldsa44_verify(sig,sizeof sig,message,sizeof message-1,context,sizeof context-1,pk);
  sig[0]^=1;
  if (!r) return fail("modified signature accepted");
  r=mldsa44_verify(sig,sizeof sig,message,sizeof message-1,(const uint8_t *)"wrong",5,pk);
  if (!r) return fail("modified context accepted");
  pk[0]^=1;
  r=mldsa44_verify(sig,sizeof sig,message,sizeof message-1,context,sizeof context-1,pk);
  pk[0]^=1;
  if (!r) return fail("modified public key accepted");
  if (mldsa44_verify(sig,sizeof sig-1,message,sizeof message-1,context,sizeof context-1,pk)==0)
    return fail("short signature accepted");
  if (mldsa44_sign(sig,&length,NULL,1,context,sizeof context-1,rnd,sk)==0 || length!=0)
    return fail("invalid message pointer/length accepted");
  demo_puts("PASS: message/signature/context/key tamper and malformed input rejection\n");
  board_print_ntt_stats();board_print_stack();
  mldsa44_clear(sk,sizeof sk);mldsa44_clear(seed,sizeof seed);mldsa44_clear(rnd,sizeof rnd);
  return 0;
}
int main(void) {
  demo_puts("Ibex ML-DSA-44 prototype clock_hz=25000000\n");
  demo_puts("DEMO ONLY: public fixed seed/randomness\n");
#ifdef BOARD_COMPARE_MODES
  for (unsigned mode=0;mode<3;++mode) {
    board_set_mode(mode);
    if (mode==1 && microbench()) return 1;
    if (run_demo()) return 1;
  }
#else
  if (board_get_mode()!=0 && microbench()) return 1;
  if (run_demo()) return 1;
#endif
  demo_puts("ALL TESTS PASSED\n");return 0;
}
