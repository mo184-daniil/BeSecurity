# 7. Files and uploads (Ф1–Ф4)

> n/a if users upload nothing. Current as of 04.12.2026. Contents — [INDEX.md](INDEX.md).

### Ф1 · File type is checked by content · высоко
- **Must be:** the server checks the type by content, not by extension; a short list is allowed.
- **How to check:** staging: upload `.html`, `.svg` or `.exe` renamed to `.jpg` → rejected. The agent: where the check is.
- **How to fix:** detect the type by the first bytes of the file (a library like `file-type`), allow only the formats you need.
- **Source:** 20·20, 27·18, 12·10.

### Ф2 · Size is limited · средне
- **Must be:** a size limit on the server and in the storage, including direct upload to a bucket via a signed URL.
- **How to check:** the agent: the limit in the code and in the bucket policy.
- **How to fix:** a limit in the handler and in the bucket settings (maximum file size).
- **Source:** 27·18, 20·20.

### Ф3 · The server picks the name, serving is safe · средне
- **Must be:** the server makes up the file name; uploads are served from a separate domain or with `Content-Disposition: attachment` — SVG and HTML do not execute on the main domain.
- **How to check:** the agent.
- **How to fix:** a random name (UUID) on save; serving from the storage domain or with the `attachment` header.
- **Source:** 20·20.

### Ф4 · An uploaded file is processed safely · высоко
- **Must be:** checking the type and size (Ф1, Ф2) is not enough — processing is dangerous too.
  - SVG is not served as an image from the main domain (it may contain JavaScript) and is not parsed with external entities (В11).
  - Archives are extracted without escaping the folder (В12) and with a limit on the extracted size (zip bomb). Images have a pixel limit. WOFF and WOFF2 fonts are compressed too: a 500-byte file expands to 300 MB.
  - ffmpeg reads only a local file; ImageMagick is up to date.
- **How to check:** the agent: Pillow with `Image.MAX_IMAGE_PIXELS = None` (protection against "bombs" is off), `sharp` with `limitInputPixels: false`; `ffmpeg -i <файл пользователя>` without `-protocol_whitelist`, `.m3u8` playlists and `concat` lists from the user; `TTFont(` from `fontTools` on someone else's font (it decompresses WOFF2 entirely and only then checks the size); the file name in HTML or in `Content-Disposition` without escaping.
- **How to fix:** forbid SVG, convert it to PNG or clean it with DOMPurify with the `svg` profile; count the size while extracting and abort above the limit (do not trust the size in the file header); fonts — in a separate process with a memory and time limit, or with a limit on the stream itself: `brotli.Decompressor().process(data, output_buffer_limit=…)`, brotli 1.2+; `ffmpeg -protocol_whitelist file,pipe`; the server picks the file name (Ф3).
- **Source:** ACS: testing-for-xxe-injection-vulnerabilities, performing-directory-traversal-testing, testing-for-xss-vulnerabilities; Р (fonts: measured 15.12.2026, 300 MB of zeros in brotli — 481 bytes).
