#ifndef QC_BOOT_FORMAT_H
#define QC_BOOT_FORMAT_H

#define QC_RAM_BASE 0x20000000u
#define QC_IMAGE_LIMIT 0x10000u
#define QC_RECORD_RAM 0x20010000u
#define QC_BOOT_SLOT 0x800000u
#define QC_STORAGE_SLOT 0x820000u
#define QC_FLASH_COMMAND 0x80003000u
#define QC_FLASH_STATUS 0x80003004u
#define QC_FLASH_DATA 0x80003008u
#define QC_BOOT_COMMIT 0x80004000u
#define QC_MANIFEST_SIZE 56u
#define QC_PROFILE_HYBRID 3u
#define QC_VERSION_FLOOR 2u
#define QC_RECORD_METADATA 36u
#define QC_RECORD_LIMIT 256u
#define QC_RECORD_ID 1u

struct qc_record_output {
  unsigned length;
  unsigned char bytes[QC_RECORD_LIMIT];
};

#endif
