#include "board.h"
#include "platform.h"
#include "ntt_accelerator.h"
#include "ntt_vectors.h"
static uint32_t in0[256],in1[256],out0[256],out1[256];
static int32_t sw0[256],sw1[256];
int board_ntt_selftest(void) {
  for (unsigned c=0;c<VECTOR_CASES;++c) {
    for (unsigned i=0;i<256;++i) {
      in0[i]=(i*123457u+42u)%NTT_ACCEL_Q;
      in1[i]=(vector_inputs[c*256+i]+NTT_ACCEL_Q-in0[i])%NTT_ACCEL_Q;
      sw0[i]=(int32_t)in0[i];sw1[i]=(int32_t)in1[i];
    }
    if (vector_modes[c]) { board_sw_invntt(sw0);board_sw_invntt(sw1); }
    else { board_sw_ntt(sw0);board_sw_ntt(sw1); }
    uint64_t begin=demo_cycles();
    int r=ntt_accel_transform_shares(BOARD_NTT,in0,in1,out0,out1,vector_modes[c],BOARD_POLL_LIMIT);
    uint64_t end=demo_cycles();
    if (r) { demo_puts("FAIL: driver\n");return 1; }
    for (unsigned i=0;i<256;++i) {
      uint32_t e0=board_canonical(sw0[i]),e1=board_canonical(sw1[i]);
      if (vector_modes[c]) {
        /* C inverse includes R; hardware inverse is normalized. */
        e0=(uint64_t)e0*8265825u%NTT_ACCEL_Q;
        e1=(uint64_t)e1*8265825u%NTT_ACCEL_Q;
      }
      if (out0[i]!=e0 || out1[i]!=e1 ||
          (out0[i]+out1[i])%NTT_ACCEL_Q!=vector_outputs[c*256+i]) {
        demo_puts("FAIL: coefficient/share case=");demo_hex32(c);
        demo_puts(" index=");demo_hex32(i);demo_puts("\n");return 1;
      }
    }
    demo_puts("PASS: NTT case=");demo_hex32(c);demo_puts(" inverse=");demo_hex32(vector_modes[c]);
    demo_puts(" driver_cycles=");demo_hex64(end-begin);demo_puts("\n");
  }
  /* Bounded wait API and mid-operation cancellation; full checked reuse follows. */
  if (ntt_accel_wait(BOARD_NTT,NTT_ACCEL_ST_OUTPUT_VALID,0)!=NTT_ACCEL_TIMEOUT) return 1;
  for (unsigned i=0;i<256;++i) {
    ntt_accel_write(BOARD_NTT,NTT_ACCEL_INPUT_SHARE0,0);
    ntt_accel_write(BOARD_NTT,NTT_ACCEL_INPUT_SHARE1,0);
  }
  ntt_accel_write(BOARD_NTT,NTT_ACCEL_CONTROL,1);
  ntt_accel_zeroize(BOARD_NTT);
  if (ntt_accel_wait(BOARD_NTT,NTT_ACCEL_ST_INPUT_READY,BOARD_POLL_LIMIT)) return 1;
  for (unsigned i=0;i<256;++i) { in0[i]=i==0?1:0;in1[i]=0; }
  if (ntt_accel_transform_shares(BOARD_NTT,in0,in1,out0,out1,0,BOARD_POLL_LIMIT)) return 1;
  for (unsigned i=0;i<256;++i) if (out0[i]!=1 || out1[i]!=0) return 1;
  demo_puts("PASS: timeout bound, mid-compute zeroize and checked recovery\n");
  for (unsigned i=0;i<256;++i) in0[i]=in1[i]=out0[i]=out1[i]=0;
  return 0;
}
int main(void) {
  demo_puts("Ibex-controlled BRAM NTT self-test clock_hz=25000000\n");
  if (board_ntt_selftest()) { demo_puts("FAIL: NTT self-test\n");return 1; }
  board_print_stack();demo_puts("ALL TESTS PASSED\n");return 0;
}
