#include <stdint.h>
#include "board.h"
#include "platform.h"
#include "reduce.h"
#include "ntt_accelerator.h"
#ifndef DEFAULT_NTT_MODE
#define DEFAULT_NTT_MODE 0
#endif
static unsigned mode = DEFAULT_NTT_MODE;
static uint32_t in0[256], in1[256], out0[256], out1[256];
static uint32_t calls[2];
static uint64_t conversion_cycles, driver_cycles, mapping_cycles;
void board_set_mode(unsigned m) { mode = m; }
unsigned board_get_mode(void) { return mode; }
uint32_t board_canonical(int32_t x) {
  /* Rounded radix-2^23 fold, valid for every signed 32-bit input.
     x = floor(x/2^23)*2^23 + low; 2^23 == 8191 (mod q).
     Rounded t is in [-256,256], t*q fits int32, and r is in (-q,q).
     This avoids a CPU divide for every coefficient. */
  uint32_t u=(uint32_t)x;
  int32_t t=(int32_t)(u>>23)-(x<0?512:0);
  t+=(u&0x7fffffu)>=0x400000u;
  int32_t r=x-t*8380417;
  return (uint32_t)(r < 0 ? r + 8380417 : r);
}
void board_reset_ntt_stats(void) {
  calls[0] = calls[1] = 0;
  conversion_cycles = driver_cycles = mapping_cycles = 0;
}
#ifdef BOARD_HOST_MODEL
/* Independent standard-domain model for HOST arithmetic integration checks.
   This substitutes for MMIO only on the host; it never proves RTL execution. */
static uint32_t mul(uint32_t a, uint32_t b) { return (uint64_t)a*b % 8380417u; }
static uint32_t power(uint32_t a, unsigned e) {
  uint32_t r = 1;
  while (e) { if (e & 1) r = mul(r,a); a = mul(a,a); e >>= 1; }
  return r;
}
static unsigned reverse8(unsigned x) {
  unsigned r = 0;
  for (unsigned i = 0; i < 8; ++i) r = (r << 1) | ((x >> i) & 1);
  return r;
}
static int transfer(int inverse) {
  unsigned k = inverse ? 256 : 0;
  for (unsigned i = 0; i < 256; ++i) out0[i] = in0[i];
  for (unsigned len = inverse ? 1 : 128;
       inverse ? len < 256 : len != 0; len = inverse ? len*2 : len/2) {
    for (unsigned base = 0; base < 256; base += 2*len) {
      uint32_t z = power(1753, reverse8(inverse ? --k : ++k));
      if (inverse) z = 8380417u-z;
      for (unsigned j = base; j < base+len; ++j) {
        uint32_t a = out0[j], b = out0[j+len];
        if (inverse) {
          out0[j] = (a+b) % 8380417u;
          out0[j+len] = mul((a+8380417u-b) % 8380417u,z);
        } else {
          b = mul(b,z);
          out0[j] = (a+b) % 8380417u;
          out0[j+len] = (a+8380417u-b) % 8380417u;
        }
      }
    }
  }
  for (unsigned i = 0; i < 256; ++i) {
    if (inverse) out0[i] = mul(out0[i],8347681);
    out1[i] = 0;
  }
  return 0;
}
#else
static int transfer(int inverse) {
  __asm__ volatile("fence iorw, iorw" ::: "memory");
  /* This board owns the device exclusively, and board_transform has already
     canonicalized every input. INPUT_READY stays high through a 256-pair load;
     checking it again before each pair repeats the same invariant. Preserve
     output polling because the BRAM version has a fetch gap between pairs. */
  ntt_accel_zeroize(BOARD_NTT);
  int result=ntt_accel_wait(BOARD_NTT,NTT_ACCEL_ST_INPUT_READY,BOARD_POLL_LIMIT);
  if(result) goto fail;
  for(unsigned i=0;i<256;++i) {
    ntt_accel_write(BOARD_NTT,NTT_ACCEL_INPUT_SHARE0,in0[i]);
    ntt_accel_write(BOARD_NTT,NTT_ACCEL_INPUT_SHARE1,0);
  }
  result=ntt_accel_wait(BOARD_NTT,NTT_ACCEL_ST_START_READY,BOARD_POLL_LIMIT);
  if(result) goto fail;
  ntt_accel_write(BOARD_NTT,NTT_ACCEL_CONTROL,inverse?3:1);
  for(unsigned i=0;i<256;++i) {
    result=ntt_accel_wait(BOARD_NTT,NTT_ACCEL_ST_OUTPUT_VALID,BOARD_POLL_LIMIT);
    if(result) goto fail;
    out0[i]=ntt_accel_read(BOARD_NTT,NTT_ACCEL_OUTPUT_SHARE0);
    out1[i]=ntt_accel_read(BOARD_NTT,NTT_ACCEL_OUTPUT_SHARE1);
  }
  result=ntt_accel_wait(BOARD_NTT,NTT_ACCEL_ST_INPUT_READY,BOARD_POLL_LIMIT);
  if(result) goto fail;
  __asm__ volatile("fence iorw, iorw" ::: "memory");
  return 0;
fail:
  ntt_accel_zeroize(BOARD_NTT);
  __asm__ volatile("fence iorw, iorw" ::: "memory");
  return result;
}
#endif
void board_transform(int32_t a[256], int inverse) {
  uint64_t t0 = demo_cycles(), t1, t2, t3;
  for (unsigned i = 0; i < 256; ++i) { in0[i] = board_canonical(a[i]); in1[i] = 0; }
  t1 = demo_cycles();
  int result = transfer(inverse);
  t2 = demo_cycles();
  if (result != NTT_ACCEL_OK) {
    demo_puts("FAIL: NTT timeout/protocol error code="); demo_hex32((uint32_t)result);
    demo_puts("\n");
#ifdef BOARD_HOST_MODEL
    __builtin_trap();
#else
    extern void ibex_finish(int);
    ibex_finish(1);
#endif
  }
  for (unsigned i = 0; i < 256; ++i) {
    uint32_t x = out0[i] + out1[i];
    if (x >= 8380417u) x -= 8380417u;
    /* R^2=2365951: Montgomery reduction gives x*R, matching invntt_tomont.
       The inverse output stays centered within (-q,q), as the C API requires. */
    a[i] = inverse ? montgomery_reduce((int64_t)x * 2365951) : (int32_t)x;
    in0[i] = in1[i] = out0[i] = out1[i] = 0;
  }
  t3 = demo_cycles();
  ++calls[inverse != 0];
  conversion_cycles += t1-t0; driver_cycles += t2-t1; mapping_cycles += t3-t2;
}
void board_print_ntt_stats(void) {
  demo_puts("NTT_STATS fwd_calls="); demo_hex64(calls[0]);
  demo_puts(" inv_calls="); demo_hex64(calls[1]);
  demo_puts(" convert="); demo_hex64(conversion_cycles);
  demo_puts(" driver="); demo_hex64(driver_cycles);
  demo_puts(" map_clear="); demo_hex64(mapping_cycles); demo_puts("\n");
}
