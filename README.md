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