# TIM package updates

The Update TIM workflow checks Tencent's official Windows release metadata daily at 02:17 UTC (10:17 UTC+8). It also supports manual runs on master. It verifies the exact vendor URL, Authenticode status and publisher, and SHA-256 before changing only TIM.nuspec and the installer URL/checksum. Same-version releases are a no-op; unexpected URLs, invalid signatures and downgrades fail closed.

Enable Settings > Actions > General > Allow GitHub Actions to create and approve pull requests for automated PR creation. The updater never approves, merges, or publishes a package. Review the Windows install/uninstall check before manually merging. GitHub may require you to approve workflow runs on bot-created PRs. The publishing workflow runs only when TIM.nuspec changes on master; use a new package version when releasing fixes.

Local read-only version check: `python scripts/update_tim.py --check-only`. Unit tests: `python -B -m unittest discover -s scripts -p "test_*.py"`. The `--verify-package` option requires Windows and does not install or publish anything.

If a public repository has no activity for 60 days, GitHub may disable scheduled workflows; re-enable Update TIM if necessary.
