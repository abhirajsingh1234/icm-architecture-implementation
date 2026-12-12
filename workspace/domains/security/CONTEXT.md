# security
Tools: hash_text, uuid_generate, base64_codec, password_generate.
Rules:
- hash_text algos: md5, sha1, sha256, sha512. Prefer sha256.
- base64_codec mode is `encode` or `decode`.
- password_generate length 8-64. Never print a generated password in the final answer unless asked.
