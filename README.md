# agents-skills

Agent skills by Emad Mokhtar, packaged as [Agent Plugins](https://agent-plugins.org/), with
one plugin per category. They work in Claude Code, GitHub Copilot, VS Code, OpenAI Codex,
Cursor, and any tool that reads `SKILL.md`.

**Documentation:** <https://emadmokhtar.github.io/agents-skills/>

## Plugins

| Plugin | What it covers |
| --- | --- |
| [`emad-blogging`](https://emadmokhtar.github.io/agents-skills/skills/emad-blogging/) | Develop, write, illustrate, and publish blog posts with an agent. |
| [`emad-coding`](https://emadmokhtar.github.io/agents-skills/skills/emad-coding/) | Coding workflow skills: commit messages, pull request titles, repository setup, and more. |
| [`emad-jobs`](https://emadmokhtar.github.io/agents-skills/skills/emad-jobs/) | Job search skills: find and track roles that fit, tailor your resume honestly, and reach the people behind a role. |
| [`emad-knowledge`](https://emadmokhtar.github.io/agents-skills/skills/emad-knowledge/) | Knowledge-capture skills: turn books and YouTube videos into recall-optimized notes, saved where you choose. |
| [`emad-podcast`](https://emadmokhtar.github.io/agents-skills/skills/emad-podcast/) | Produce podcast episodes from voice notes through editing and publication. |

## Install

Claude Code:

```text
/plugin marketplace add EmadMokhtar/agents-skills
/plugin install emad-coding@emad-skills
```

Claude app (claude.ai, Claude Desktop, Cowork): open **Customize**, then **Plugins**, choose
**Add**, then **Add marketplace**, and enter `EmadMokhtar/agents-skills`.

GitHub Copilot CLI:

```bash
copilot plugin install EmadMokhtar/agents-skills:plugins/emad-coding
```

OpenAI Codex:

```bash
codex plugin marketplace add EmadMokhtar/agents-skills
```

Cursor and other tools:

```bash
npx skills add EmadMokhtar/agents-skills --skill conventional-commits -a cursor
```

Every option, including VS Code, is in the
[install guide](https://emadmokhtar.github.io/agents-skills/install/).

## Contributing

See the [contributing guide](https://emadmokhtar.github.io/agents-skills/contributing/).

## License

[MIT](LICENSE)
