# Game Collaboration for Codex

[中文](#中文) · [English](#english)

## 中文

适用于想在 Codex 的计划模式里先定分工、再协同开发游戏的人。**Antigravity（反重力）负责画面、美术和视觉实现**，包括把素材接进游戏。**Codex 用 ImageGen 制作所需图片，负责玩法、数据、后端、联调和最终验收。** 新场景或整体改版先定美术方向，常规改动沿用项目风格。

### 安装和使用

仅在你点名调用 `$game-collaboration` 时启用，分工仅适用于本次任务。安装时请保留 `agents/openai.yaml` 中的 `allow_implicit_invocation: false`。无需添加全局或项目级 `AGENTS.md` 规则。

1. 下载 [GitHub 最新版本](https://github.com/shjhdu/game-collaboration-skill/releases/latest)，把 `SKILL.md`、`agents/` 和完整的 `scripts/` 放进 `~/.agents/skills/game-collaboration/`，保留目录结构。已在 `~/.codex/skills/game-collaboration/` 安装的用户可就地更新。请同时更新 `run_agy.py` 和 `agy_guard.py`。 [Codex 技能安装说明](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)
2. 视觉协作需要 Python 3.8 或更新版本，以及官方 Antigravity CLI。安装后在终端运行 `agy` 完成 Google 登录。需要生成图片的任务使用支持 ImageGen 的 Codex 环境。 [Antigravity 安装指南](https://antigravity.google/docs/getting-started/?tab=cli)
3. 在游戏项目的 Codex 聊天中切到 **Plan Mode**，点名调用 `$game-collaboration` 并写上需求。 [Codex 计划模式说明](https://learn.chatgpt.com/docs/app/slash-commands)

```text
$game-collaboration 加一个背包面板，支持手柄操作、道具详情和本地存档。
```

计划会写明负责人、界面数据和事件、素材规格、允许修改的路径和验收办法。确认后切到实施模式，在同一个聊天里让 Codex 实施已确认的计划。纯后端任务由 Codex 处理。

### 文件和权限

仅使用可信的官方 CLI 和本机配置。简报会发送给 Google，CLI 也可能在本机保存对话记录。请先审阅要分享的文本，排除凭据、个人信息和未获准分享的代码。使用普通的 UTF-8 文件，并避开符号链接和目录联接。

交接脚本先发送一条固定的就绪请求，再把获准分享的简报和代码片段以文本发送给 Google。Antigravity 返回视觉代码，Codex 审阅后应用，并运行项目预览和测试。截图由 Codex 在本地查看，可以把获准分享的布局观察整理成文字。

实测 Windows 版 `agy 1.5.31` 在工具配置不同时仍返回相同的 60 项 `init.tools`。脚本只识别已核对的完整清单或仅含结束、消息工具的清单，也接受空清单。临时代理配置为空工具集，设有严格权限和明确的拒绝规则。脚本会核对代理、工作目录、会话编号、启动钩子回执和配置文件，并用工具执行前钩子拒绝调用。工具活动会导致交接中止或结果丢弃。这些是 CLI 级限制，无法提供操作系统沙箱的隔离保证。用户级钩子执行失败时，CLI 可能继续运行。 [代理配置](https://antigravity.google/docs/subagents/?app=cli) · [权限](https://antigravity.google/docs/permissions/) · [钩子](https://antigravity.google/docs/hooks/)

在 Skill 目录运行 `python scripts/run_agy.py --check` 可单独测试连接和启动校验。自检会向 Google 发送一次固定请求，可能消耗额度。正常交接已包含这一步。若工具清单改变、缺少启动回执或认证失败，按计划采用备选分工，保留具体报错和 `agy --version` 的结果。

## English

Plan the division of work in Codex before making changes to a game. **Antigravity owns art direction and visual implementation**, including integrating assets into the game. **Codex uses ImageGen for requested images and owns gameplay, data, backend work, integration, and final verification.** Agree on a visual direction for new scenes or broad redesigns. Follow the project's style for routine changes.

### Install and use

Invoke `$game-collaboration` explicitly for each task. Keep `allow_implicit_invocation: false` in `agents/openai.yaml`. Installation requires no global or project `AGENTS.md` rules.

1. Download the [latest GitHub release](https://github.com/shjhdu/game-collaboration-skill/releases/latest). Copy `SKILL.md`, `agents/`, and the complete `scripts/` directory into `~/.agents/skills/game-collaboration/`, preserving their directory structure. If you installed the skill under `~/.codex/skills/game-collaboration/`, update it there. Keep `run_agy.py` and `agy_guard.py` together. [Codex skill installation](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)
2. Visual delegation requires Python 3.8 or later and the official Antigravity CLI. Run `agy` in a terminal to sign in with Google. Use a Codex environment with ImageGen for work that needs new or edited images. [Antigravity installation](https://antigravity.google/docs/getting-started/?tab=cli)
3. Open **Plan Mode** in a local Codex chat for your game project. Mention `$game-collaboration` and describe the feature. [Codex Plan Mode](https://learn.chatgpt.com/docs/app/slash-commands)

```text
$game-collaboration Add an inventory screen with controller input, item details, and local saves.
```

The plan records owners, UI data and events, asset specs, permitted edit paths, and acceptance checks. Once you approve it, switch to implementation mode and ask Codex to implement the approved plan in the same chat. Codex handles backend-only tasks directly.

### Files and permissions

Use a trusted official CLI and trusted local configuration. Briefs go to Google and the CLI may retain local conversation history. Review the text first and exclude credentials, personal information and unapproved code. Use a regular UTF-8 file with no symlinks or junctions in its path.

The runner sends a fixed readiness probe before sending the approved brief and code excerpts to Google as text. Antigravity returns visual code. Codex reviews it, applies approved changes, and runs the integrated preview and tests. Codex reviews screenshots locally and can share approved layout observations as text.

On Windows, `agy 1.5.31` reported the same 60 entries in `init.tools` across different tool configurations. The runner recognizes only the exact observed catalog or a subset of the two messaging and completion tools, including an empty list. It configures an empty agent tool set, strict permissions and explicit deny rules. It verifies the agent, workspace, conversation ID, startup hook receipt and configuration files. A pre-tool hook rejects calls. Observed tool activity stops the handoff or discards its result. These CLI controls provide no OS sandbox guarantee. The CLI can continue if a user hook fails to run. [Agent configuration](https://antigravity.google/docs/subagents/?app=cli) · [Permissions](https://antigravity.google/docs/permissions/) · [Hooks](https://antigravity.google/docs/hooks/)

Run `python scripts/run_agy.py --check` from the skill directory for a standalone live check. It sends one fixed request to Google and can consume quota. Normal handoffs already include this check. If the catalog changes, the startup receipt is missing, or authentication fails, record the specific error and `agy --version` and use the agreed fallback.

## License

[MIT](LICENSE)
