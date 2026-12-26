# ss14-datagen

prototype reifier for Space Station 14 (and RobustToolbox)

## Methodology
1. discover all the prototypes and partial definitions in a repository from a **generator file**
2. flatten out inheritance trees as much as possible to produce fully-formed prototype data
3. inheritance and partials are kinda **the same thing**
4. pack it together and gzip it
5. ???
6. profit

## Setting up a new repository

### Create a CI generator file for the branch+repo combination
(see, for example, `generators/starlight-ci-dev.json`)

Experimentally, the set of options included in that file makes for the smallest repository size:
```
git clone <repo> --recurse-submodules --filter=tree:0 --also-filter-submodules --branch=<branch> ${REPO_LOCATION}
```

```
2329392 /tmp/repo1  (--filter=tree:0)
2332996 /tmp/repo2  (--depth=1)
2419628 /tmp/repo3  (--filter=blob:none)
3862056 /tmp/repo4  (full clone)
```

You can then test this by running `./test_ci.sh <your_generator_file>`. 
(`DRY_RUN=true` will force usage of `/tmp/repo` every time, rather than a randomly generated path)

### Update manifest.json
Assign your new server/branch combo a name in manifest.json and point it at your new generator file.
(This will cause the CI to automatically pick up your generator.)


## stupid testing tools
so basically, `jq`

### convert everything to JSON so you can jq it
```sh
uv run to_json.py [output].json [input].yml.gz

uv run to_json.py export_sl_client.json ../ss14-datagen-cs-distrib/dist/starlight-dev-client.yml.gz
uv run to_json.py export_sl_server.json ../ss14-datagen-cs-distrib/dist/starlight-dev-server.yml.gz
```

### make a 'schema' file (list of IDs)
```sh
jq 'group_by(.type) | map({ (.[0].type): . | map(.id)}) | add' <export_sl_server.json >export_sl_schema.json
```

### compare client/server views of a prototype
```sh
source compare.sh       # assumes export_sh_client/server.json
vscdiff [type] [ident]  # Visual Studio Code
termdiff [type] [ident] # git-diff

vscdiff entity PlushieLizard
```
```sh
./compare.sh [db1] [db2] [type] [ident]

./compare.sh export_sl_client.json export_sl_server.json entity PlushieLizard
```