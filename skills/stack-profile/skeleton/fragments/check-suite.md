```bash
python3 tool/checks.py                    # the full suite: every check of every component
python3 tool/checks.py --base <commit>    # only the components changed since <commit>, and those that use them
python3 tool/checks.py --component <name> # one component
```

During a task `--base <base commit>` is the full suite: it covers every component the change can affect. CI always runs all of them. The commands behind it are in `.maker-kit/stack/stack.json`, listed in [STACK.md](STACK.md). A component is skipped until its scaffold exists. Never change a check to make it pass.
