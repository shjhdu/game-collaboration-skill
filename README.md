# Game Collaboration for Codex

[中文](#中文) · [English](#english)

## 中文

适用于想在 Codex 的计划模式里先定分工、再协同开发游戏的人。**Antigravity（反重力）负责画面、美术和视觉实现**，包括把素材接进游戏。**Codex 用 ImageGen 制作所需图片，负责玩法、数据、后端、联调和最终验收。** 新场景或整体改版先定美术方向，常规改动沿用项目风格。

### 安装和使用

1. 下载 [v0.1.0 源码包](https://github.com/shjhdu/game-collaboration-skill/archive/refs/tags/v0.1.0.zip)，把 `SKILL.md`、`agents/` 和 `scripts/` 放进 `~/.agents/skills/game-collaboration/`，保留目录结构。已在 `~/.codex/skills/game-collaboration/` 安装的用户可就地更新。 [Codex 技能安装说明](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)
2. 视觉协作需要 Python 3.8 或更新版本，以及官方 Antigravity CLI。安装后在终端运行 `agy` 完成 Google 登录。需要生成图片的任务使用支持 ImageGen 的 Codex 环境。 [Antigravity 安装指南](https://antigravity.google/docs/getting-started/?tab=cli)
3. 在游戏项目的 Codex 聊天中切到 **Plan Mode**，点名调用 `$game-collaboration` 并写上需求。 [Codex 计划模式说明](https://learn.chatgpt.com/docs/app/slash-commands)

```text
$game-collaboration 加一个背包面板，支持手柄操作、道具详情和本地存档。
```

计划会写明负责人、界面数据和事件、素材规格、允许修改的路径和验收办法。确认后切到实施模式，在同一个聊天里让 Codex 实施已确认的计划。纯后端任务由 Codex 处理。

### 文件和权限

实施阶段，Codex 先核对临时会话的工具清单，再把任务简报和获准分享的代码片段以文本发送给 Google。反重力返回视觉代码，Codex 审阅后应用，并运行项目预览和测试。首版要求会话禁用文件访问、终端、网页和 MCP 工具。若本机 CLI 无法确认这些限制，或遇到认证、地区、用量问题，按计划采用备选分工。截图由 Codex 在本地查看，可以把获准分享的布局观察整理成文字。 [Antigravity 权限说明](https://antigravity.google/docs/permissions/#cli-fine-grained-permissions)

## English

Plan the division of work in Codex before making changes to a game. **Antigravity owns art direction and visual implementation**, including integrating assets into the game. **Codex uses ImageGen for requested images and owns gameplay, data, backend work, integration, and final verification.** Agree on a visual direction for new scenes or broad redesigns. Follow the project's style for routine changes.

### Install and use

1. Download the [v0.1.0 source archive](https://github.com/shjhdu/game-collaboration-skill/archive/refs/tags/v0.1.0.zip). Copy `SKILL.md`, `agents/`, and `scripts/` into `~/.agents/skills/game-collaboration/`, preserving their directory structure. If you installed the skill under `~/.codex/skills/game-collaboration/`, update it there. [Codex skill installation](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)
2. Visual delegation requires Python 3.8 or later and the official Antigravity CLI. Run `agy` in a terminal to sign in with Google. Use a Codex environment with ImageGen for work that needs new or edited images. [Antigravity installation](https://antigravity.google/docs/getting-started/?tab=cli)
3. Open **Plan Mode** in a local Codex chat for your game project. Mention `$game-collaboration` and describe the feature. [Codex Plan Mode](https://learn.chatgpt.com/docs/app/slash-commands)

```text
$game-collaboration Add an inventory screen with controller input, item details, and local saves.
```

The plan records owners, UI data and events, asset specs, permitted edit paths, and acceptance checks. Once you approve it, switch to implementation mode and ask Codex to implement the approved plan in the same chat. Codex handles backend-only tasks directly.

### Files and permissions

During implementation, Codex checks the temporary session's tool list before sending the approved brief and code excerpts to Google as text. Antigravity returns visual code. Codex reviews it, applies the approved changes, and runs the integrated preview and tests. This version requires a session with file, shell, web, and MCP tools disabled. If the CLI cannot confirm that scope, or authentication, regional availability, or quota blocks the call, Codex uses the fallback in the plan. Codex reviews screenshots locally and can pass along approved layout observations as text. [Antigravity permissions](https://antigravity.google/docs/permissions/#cli-fine-grained-permissions)

## License

[MIT](LICENSE)
