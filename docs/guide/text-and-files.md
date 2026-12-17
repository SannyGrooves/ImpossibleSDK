<!-- page: group="Guide" order=3 sources=include/impossible/text.h,include/impossible/file.h,include/impossible/clipboard.h,src/file.c,src/text.c,src/clipboard.c reviewed=2026-12-17 -->
# Text and files

How do you read, build and save text? Paths and text are UTF-8 everywhere, `im_read` reads a whole file into memory, `im_file_reader` streams a file in bounded chunks, and a file you write is there complete or not at all.

## What does it look like together?

This program reads a file, says how long it is, and keeps a copy.

```c program=copy_file tier=0
#include <impossible/file.h>
#include <impossible/text.h>

int im_main(void) {
    int count;
    char **args = im_args(&count);
    if (!args || count != 3) {
        im_print("copy_file <from> <to>\n");
        return 2;
    }
    char *data;
    size_t length;
    if (im_read(args[1], 64 << 20, &data, &length) != IM_OK) return 1;

    im_text said = {0};
    im_add_number(&said, length, 1);
    im_add(&said, " bytes\n");
    bool told = !said.failed && im_print(said.data);
    im_text_free(&said);

    im_result kept = im_write(args[2], data, length, true, "copy");
    im_free(data);
    im_args_free(args);
    return told && kept == IM_OK ? 0 : 1;
}
```

## Why does im_read ask for a limit?

So that a huge or endless file cannot take all the memory. It returns `IM_TOO_LARGE` and reads nothing more.

## How is a write safe?

`im_write` writes a temporary file beside the real one and renames it over. A program that is stopped in the middle leaves the old file whole. The last argument is part of the temporary name, so two writers at once need different ones. Check `im_is_link` when a tool must refuse symbolic links, junctions or mount points at a destination or ancestor path.

> [!TIP]
> With `replace` false, only one of several writers makes the file; the others get `IM_EXISTS`. That is a simple lock between programs.

## How do I stream a large or live file?

Use `im_file_reader_open`, `im_file_reader_read` and `im_file_reader_close` when a file may be too large for memory or is still open for append by another writer. Consume only `*bytes_read` bytes per call, stop at end of file when `im_file_reader_read` returns `IM_OK` with `got == 0`, and treat any non-`IM_OK` return as an error rather than end of file:

```c program=stream_file tier=0
#include <impossible/file.h>
#include <impossible/text.h>

int im_main(void) {
    int count;
    char **args = im_args(&count);
    if (!args || count != 2) {
        if (args) im_args_free(args);
        return 2;
    }
    im_file_reader *reader = NULL;
    im_result opened = im_file_reader_open(args[1], &reader);
    im_args_free(args);
    if (opened != IM_OK) return opened == IM_SHARING_VIOLATION ? 3 : 1;
    char chunk[4096];
    size_t got = 0, lines = 0;
    im_result status = IM_OK;
    while ((status = im_file_reader_read(reader, chunk, sizeof chunk, &got)) == IM_OK && got > 0) {
        for (size_t i = 0; i < got; i++) {
            if (chunk[i] == '\n') lines++;
        }
    }
    im_file_reader_close(reader);
    if (status != IM_OK) return 1;
    im_text out = {0};
    im_add_number(&out, lines, 0), im_add(&out, "\n");
    bool printed = !out.failed && im_print(out.data);
    im_text_free(&out);
    return printed ? 0 : 1;
}
```

## What if another program has the file open?

An indexer, an antivirus or a rename in progress can hold a file for a moment, or lock part of it. `im_read` and `im_write` wait that out, trying again every few milliseconds for up to 2 seconds from the first refusal, then give `IM_FAILED`. A write with `replace` false that finds its name taken is not held: it gives `IM_EXISTS` and does not wait. `im_file_reader_open` and `im_file_reader_read` never retry after a refusal: they return `IM_SHARING_VIOLATION`, `IM_ACCESS_DENIED`, `IM_MISSING` or `IM_FAILED` immediately (though `im_file_reader_read` still performs a synchronous read on the underlying handle).

## What does each result mean?

| Result | Meaning |
| --- | --- |
| `IM_OK` | Done |
| `IM_EXISTS` | There is one already |
| `IM_MISSING` | The file or its folder is not there |
| `IM_TOO_LARGE` | More than the limit you gave |
| `IM_FAILED` | Windows refused, or there was no memory |
| `IM_SHARING_VIOLATION` | Another program holds the file without sharing |
| `IM_ACCESS_DENIED` | Permission was refused |

## How do texts grow?

Start an `im_text` as `{0}` and add to it. When memory runs out it stays as it was and `failed` is set, so you can add many times and look once at the end. [text.h](site:api-text.html) has the rest.

## How do I read and write the clipboard?

Clipboard support lives in [clipboard.h](site:api-clipboard.html) at Tier 2, separate from Tier 1 `im_win_host_init` so Tier 1 window programs never pull Tier 2 imports. Use `im_clipboard_set_text` and `im_clipboard_get_text` for UTF-8 Unicode text, `im_clipboard_list_formats` to enumerate every offered format ID and complete name without triggering delayed rendering, `im_clipboard_get_format_size` to query one format's memory size, `im_clipboard_set_files` and `im_clipboard_get_files` for validated `CF_HDROP` file lists, `im_clipboard_set_private_with_text` and `im_clipboard_get_private` for a private format paired with a plain-text fallback, and `im_win_host_add_clipboard` to attach the Tier 2 clipboard callbacks onto an initialized `im_host` table. Busy clipboards wait a bounded time (under 1 second) before reporting `IM_CLIPBOARD_ERR_BUSY`, and malformed blocks are refused with `IM_CLIPBOARD_ERR_MALFORMED`.
