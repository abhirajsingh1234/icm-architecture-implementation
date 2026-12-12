# files
Sandbox-only file access. Paths are relative to the sandbox (e.g. `sales.csv`).
Tools: read_file, write_file, list_dir, search_files.
Rules:
- read_file truncates at 4000 chars; use search_files for large files.
- write_file overwrites silently; list_dir first if the file might exist.
- Never use `..` or absolute paths; they are rejected.
