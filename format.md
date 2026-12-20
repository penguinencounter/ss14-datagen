## export_raw/export_partials format

each of these files is a list of prototypes or partials.

there are some special keys that have meaning:
- `!repr` means that this was originally a scalar value, but due to an added `!tag`, it needs to be represented as a dict
