# Contributing to PawDeck

Use a clean checkout and a branch. Keep code, comments and documentation in English. Use the public name PawDeck and simulated data in previews.

1. Use 64-bit Python 3.13 or 3.14 on Windows and create a virtual environment. Install `requirements.txt`.
2. Keep user preferences in the local profile. Discover apps through Windows or the Start menu. Respect the user's default browser and support custom game directories. Do not commit machine IDs, private shortcuts, configuration, tokens, certificates or account-specific paths.
3. Keep target resolution and macro definitions on the PC. Enforce permissions on the server. Keep request handlers bounded and state reads free of OS polling. Add tests for invalid input, denial, timeout and normal use.
4. Run `python -m unittest discover -s tests -v` and `node --check` on each changed JavaScript file. Review at landscape tablet sizes. Use disposable profiles and simulated inputs.
5. Update [the guides](guides/setup.md), the changelog and `tools/package.py` when files change. Run the [build workflow](.github/workflows/app.yml) on the proposed commit. Check both downloads and the site before tagging.
6. Submit a pull request describing user impact, migration and any hardware checks still needed. By contributing, you agree to distribute your contribution under the project’s [MIT license](LICENSE).

Report security concerns through [the private reporting process](SECURITY.md).
