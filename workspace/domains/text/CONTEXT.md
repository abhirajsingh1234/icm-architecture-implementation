# text
Pure string utilities, no file access (read the file first via `files`).
Tools: word_count, regex_extract, text_diff, json_format.
Rules:
- regex_extract uses Python `re`; returns one match per line.
- text_diff compares two strings line by line (unified diff).
- json_format fails on invalid JSON; report the error, don't guess a fix.
