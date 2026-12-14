# Release checklist

1. Verify the working tree and inspect every tracked file. Exclude media, transcripts, secrets, local paths, runtime directories and credentials. Review commit and tag identities separately.
2. Run the installation and removal scripts with a disposable CODEX_HOME. Verify that unrelated links and user data survive.
3. Run offline tests, the optional macOS smoke test, shell syntax checks, Ruff and the Agent Skills validator. Test one authorized URL and repeat it to confirm cache hits.
4. Inspect the lock snapshot and package licenses. Run `python -m pip check` in the active runtime. In a separate audit environment run `pip-audit -r requirements.lock --no-deps --disable-pip`. This checks published advisories for listed Python versions only.
5. Review the [privacy notes](privacy.md) and [third-party inventory](dependencies.md). Recheck model digests against trusted upstream metadata when updating the model set.
6. Inspect the version in SKILL.md, scripts/vis/__init__.py and CHANGELOG.md. Verify the Git archive from a clean directory. GitHub Actions runs only after the workflow is enabled on a remote repository.

The installer uses direct requirements and a compatible NumPy range for interpreter portability. For the tested Python 3.12 environment, install `requirements.lock` with pip before running the installer to reproduce the recorded versions. The snapshot pins versions and does not authenticate wheel bytes. Test changes to the private whisper.cpp language binding when upgrading pywhispercpp.

The archive should contain source and documentation only. Publishing, pushing tags and running hosted CI are separate release decisions.
