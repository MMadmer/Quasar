# Taking changes from Strata

Quasar was forked from [Strata](https://github.com/Niko1221/Strata) 0.1.82 (commit `51c71e19b`) and renamed; the
last version taken is 0.2.33 (commit `4f07a6b18`). The engine of Quasar is numbered from 0.2.0 on its own. The product
version that the terminal prints stays the one of the Strata version taken, and engine versions below 0.2.0, with the
measurements made with them, are Strata's.

The branch `upstream` holds each taken Strata version after `tools/quasar/rename_upstream.py` and nothing else. A merge
into `quasar` then compares renamed files with renamed files, so only the real changes can conflict.

## A new version

The script needs Python 3.12 or later.

```
git fetch origin main
git worktree add ../upstream upstream
cd ../upstream
git read-tree -u --reset <strata commit>
python <quasar>/tools/quasar/rename_upstream.py .
git add -A
git commit -m "Strata <version> (<commit>) under the name Quasar"
python <quasar>/tools/quasar/check_rename.py <strata commit> upstream
cd <quasar>
git merge upstream
git worktree remove ../upstream
```

`check_rename.py` must list nothing but links to the repository. Use the scripts of the `quasar` branch, also when it has changed since the last merge.

## What keeps the old name

- **Formats and stored keys:** the `.strata` file extension, metadata keys such as `strata.ple.format`, the headers of
  pack indexes and cost files, and the storage keys of the app. Files made by either program stay readable by both.
- **Other people's work:** licences, notices, recorded measurements, model repositories and links to Strata's own
  issues and pull requests.

`STRATA_X` in the environment or in a configuration's `env` counts as `QUASAR_X` where `QUASAR_X` is not set.
