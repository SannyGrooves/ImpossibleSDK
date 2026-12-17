/* Impossible SDK: files and folders, with UTF-8 paths. Tier 0. */
#pragma once
#include <impossible/base.h>

#ifdef __cplusplus
extern "C" {
#endif

/* What became of a file operation. */
typedef enum im_result {
    IM_OK,
    IM_EXISTS,
    IM_MISSING,
    IM_TOO_LARGE,
    IM_FAILED,
    IM_SHARING_VIOLATION,
    IM_ACCESS_DENIED
} im_result;

/* An open sequential file reader. Closed with im_file_reader_close. */
typedef struct im_file_reader im_file_reader;

/* The whole file in new memory, with a zero after it. Refuses more than most bytes. A file another program holds or
   locks for a moment is waited out, for up to 2 s from the first refusal. */
im_result im_read(const char *path, size_t most, char **data, size_t *length);

/* Opens a file for sequential streaming reads with read, write and delete sharing. Zeroes *out when out is not NULL
   and leaves *out NULL on every failure. Refusals such as IM_SHARING_VIOLATION, IM_ACCESS_DENIED and IM_MISSING are
   returned immediately without waiting. */
im_result im_file_reader_open(const char *path, im_file_reader **out);

/* Reads up to capacity bytes into buffer and writes the byte count to *bytes_read (zeroed on entry when not NULL).
   Returns IM_OK with *bytes_read > 0 on data, IM_OK with *bytes_read == 0 at end of file or when capacity is zero,
   and a non-IM_OK status with *bytes_read == 0 immediately on read failure or invalid arguments. */
im_result im_file_reader_read(im_file_reader *reader, IM_MEMORY void *buffer, size_t capacity, size_t *bytes_read);

/* Closes the file handle and frees reader. Safe to call with NULL. */
void im_file_reader_close(im_file_reader *reader);

/* Writes a file so that it is there complete or not at all. With replace false
   it makes the file once: whoever is second gets IM_EXISTS, and a taken name found
   is not waited for. The unique part names the temporary file and must differ
   between callers. A name another program
   holds for a moment is waited out, for up to 2 s from the first refusal. */
im_result im_write(const char *path, const IM_MEMORY void *data, size_t length, bool replace, const char *unique);

/* Makes one folder; IM_OK too when it is there. */
im_result im_make_folder(const char *path);

/* Moves a file or folder within a disk. Never replaces: IM_EXISTS when the new path is taken. */
im_result im_move(const char *from, const char *to);

/* Deletes a file, not a folder. */
im_result im_delete(const char *path);

/* Whether anything is at the path, file or folder. */
bool im_exists(const char *path);

/* Whether the path names a reparse point (symbolic link, junction or mount point). Returns false when the path is
   NULL, missing or cannot be queried. */
bool im_is_link(const char *path);

/* Calls each for every entry but . and .., until it gives false. */
im_result im_list(const char *path, bool (*each)(IM_CONTEXT void *user, const char *name, bool folder), IM_CONTEXT void *user);

/* All of standard input; IM_TOO_LARGE above most bytes, and IM_FAILED when it
   cannot be read or there is no memory. */
im_result im_read_input(size_t most, char **data, size_t *length);

/* Microseconds since 1970, UTC. */
uint64_t im_now(void);

#ifdef __cplusplus
}
#endif
