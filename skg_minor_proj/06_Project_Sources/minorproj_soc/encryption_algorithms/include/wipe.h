#ifndef QC_WIPE_H
#define QC_WIPE_H

#include <stddef.h>

static inline void qc_wipe(void *buffer, size_t length) {
  volatile unsigned char *cursor = buffer;
  while (length--) *cursor++ = 0;
}

#endif
