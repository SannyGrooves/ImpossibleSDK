/* Impossible SDK: test-only file fault injection and instrumentation hooks. Tier 0 test builds only.
   Link ImpossibleFileTest before ImpossibleSDK; shipping builds refuse binaries carrying its .imtest section. */
#pragma once
#include <impossible/base.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Which file operation boundary a test fault targets. */
typedef enum im_file_fault_kind {
    IM_FILE_FAULT_NONE = 0,
    IM_FILE_FAULT_WRITE = 1,
    IM_FILE_FAULT_WRITE_SHORT = 2,
    IM_FILE_FAULT_WRITE_ZERO = 3,
    IM_FILE_FAULT_FLUSH = 4,
    IM_FILE_FAULT_REPLACE = 5,
    IM_FILE_FAULT_ABANDON_BEFORE_REPLACE = 6,
    IM_FILE_FAULT_STAGE_EXISTS = 7,
    IM_FILE_FAULT_READ_ALLOC = 8
} im_file_fault_kind;

/* Observed file-operation counters recorded by ImpossibleFileTest. */
typedef struct im_file_test_stats {
    uint64_t write_calls;
    uint64_t flush_calls;
    uint64_t replace_calls;
    uint64_t read_alloc_calls;
    uint64_t collision_retries;
    uint64_t abandoned_cleaned;
} im_file_test_stats;

/* Clears all active fault injections and zeroes all test counters. */
void im_file_test_reset(void);

/* Arms a one-shot fault on kind after after_calls successful invocations of that boundary (0 fails the very next). */
void im_file_test_fail_next(im_file_fault_kind kind, uint32_t after_calls);

/* Returns a snapshot of the observed file-operation counters since the last im_file_test_reset. */
im_file_test_stats im_file_test_get_stats(void);

#ifdef __cplusplus
}
#endif
