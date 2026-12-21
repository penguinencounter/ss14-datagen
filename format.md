## export_raw/export_partials format

each of these files is a list of prototypes or partials.

there are some special keys that have meaning:
- `!repr` means that this was originally a scalar value, but due to an added `!tag`, it needs to be represented as a dict

## bundle manifest file format
- `format`: number representing the schema version
- `id`: string with the bundle's identifier
- `commit`: commit that the bundle was built from
- `date`: unix timestamp of build creation
- `content`: relative path to flattened prototype data
- `lang`: relative path to i18n tokens

## bundle content file format
- it's gzipped JSON. we can use DecompressionStream with `gzip` to decompress it on the client
  - repository size matters! we only get 1 GB from GitHub Pages...
- (i'd like to `brotli`, but that's Firefox+Safari only (please hurry up, chromium!!))
- top-level list of resolved prototypes. client is responsible for indexing it appropriately

## bundle language file format
- probably gzipped json again (virtual filesystem though)
- [fluent.js](https://github.com/projectfluent/fluent.js/)
- need to reimplement `LocalizationManager.Functions.cs` :pensive:
  - https://github.com/projectfluent/fluent/issues/78
  - https://github.com/projectfluent/fluent.js/issues/114