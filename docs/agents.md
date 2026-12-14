# Agent integration

Use a trusted, persistent checkout. Run the command for the target host from the repository root. Each installer creates a local symbolic link and reuses the same runtime. It refuses to replace an unrelated directory. Grant the host permission to execute the local script, read the selected media and write to the chosen output directory. Keep network access limited to authorized sources.

## Codex

```sh
./install.sh codex
"${CODEX_HOME:-$HOME/.codex}/skills/video-intelligence-skill/scripts/vis.sh" --doctor
```

On the next turn select `$video-intelligence-skill` or type `$video-intelligence-skill 请用中文分析这段课，标注公式和时间戳。 lecture.mp4`. If discovery is stale, open a new chat. If a client only scans the shared Agent Skills directory, manually link this checkout under `~/.agents/skills/video-intelligence-skill` instead. Avoid registering duplicate copies.

The bundled `agents/openai.yaml` sets a display name and prompt. Check the active tools before claiming native video input. [OpenAI video understanding](https://developers.openai.com/api/docs/guides/tools-video-understanding) describes GPT-6.3 Astra and its API tool. Tool access, billing and media transfer depend on the host. A connected video tool may upload local files even for metadata. VIS implements no API client. Prefer native inspection when access, privacy and cost permit it. Otherwise run the CLI and inspect local artifacts within the user's consent. See [Codex skills](https://developers.openai.com/codex/skills/).

## Claude Code

```sh
./install.sh claude
~/.claude/skills/video-intelligence-skill/scripts/vis.sh --doctor
```

Open a local session and use `/video-intelligence-skill Compare the two recordings in Chinese. first.mp4 second.mp4`. If the command is missing, verify the link under `~/.claude/skills/` and restart the session. Use the local CLI if native media input is absent. Read image files with a vision-capable model. See [Claude Code skills](https://code.claude.com/docs/en/skills).

## Gemini CLI

```sh
./install.sh gemini
~/.gemini/skills/video-intelligence-skill/scripts/vis.sh --doctor
```

Start a local CLI session, check `/skills list` and request `Use video-intelligence-skill in academic mode for lecture.mp4. Include methods and evidence in Chinese.` Allow skill activation when prompted. Check for a higher-priority shared or project copy if resolution differs. See [Gemini CLI skills](https://geminicli.com/docs/cli/skills/).

## Other hosts

Run `./install.sh none` and point the host at [SKILL.md](../SKILL.md). Supply the full path to the launcher and the original input working directory. Hosts without shell access can analyze an evidence package only when you authorize sharing. Include the result directory and its sibling video directory so relative paths work. Exclude raw media by default.

## Remove or move

Run `./uninstall.sh codex`, `./uninstall.sh claude` or `./uninstall.sh gemini` before moving the checkout. Reinstall after moving. Each command removes only that agent's matching link. The runtime, FFmpeg, models, user configuration, checkout and output persist. After removing every link, inspect the runtime and output directories and delete only items you no longer need. If you used a custom VIS_HOME or CODEX_HOME, keep the same environment for subsequent runs.
