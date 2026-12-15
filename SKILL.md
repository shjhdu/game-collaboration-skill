---
name: game-collaboration
description: "Plan and deliver game changes with Codex and Google Antigravity (agy). Invoke $game-collaboration in Codex Plan Mode to define visual, image asset, gameplay, backend, and integration responsibilities before implementation."
---

# Game development collaboration

Use this workflow only when the user explicitly invokes `$game-collaboration`. Start in Codex Plan Mode. Carry the approved handoff into implementation for that task only. Keep the workflow in this skill and leave project and global instructions unchanged.

## Plan in Codex

Inspect the relevant project files in read-only mode. Identify the engine, the current design conventions, how to preview the feature, and any existing interfaces or asset constraints. Keep external delegation, image generation, temporary workspaces, and edits for implementation.

Confirm decisions that materially affect the result. For a new scene or a broad redesign, settle the visual direction, layout priorities, and target screens or inputs with the user. Present grounded options if the direction is open. For routine visual changes, use the project's established style. Resolve any uncertainty about which project material the user can share with Google before it enters the handoff.

Assign each deliverable to one owner. Google Antigravity handles visual direction and implementation, including layout, styling, lighting, camera, animation, feedback, and placing assets in the game as relevant. Codex uses ImageGen for requested image assets and owns game behavior, game state, saves, networking, APIs, backend work, integration, and verification. Omit delegation for backend-only tasks. Follow any task-specific division requested by the user.

Include these details in the proposed plan at the level needed for implementation:

- **Outcome and acceptance.** Identify what the player will see and do, the relevant runtime states, and the preview or tests that will demonstrate the result.
- **Handoff.** For each deliverable, record the owner, inputs, approved paths to edit or create, output, and dependencies. List the text or files that may be staged for Antigravity separately from the paths it may edit.
- **Contracts.** Define the data and events crossing the UI boundary, including representative states or fixtures. Specify needed image style, dimensions, alpha channel, file format, import path, and when each image will be available.
- **Sequence and fallback.** Identify tasks that can proceed in parallel, shared-file edits that need sequential handoff, and who completes the affected work if Antigravity or ImageGen is unavailable.

Begin implementation when the user authorizes the plan and leaves Plan Mode. If explicitly invoked in implementation mode without an approved handoff, ask the user to start in Plan Mode.

## Implement the agreed handoff

Codex establishes the shared contract or fixtures and produces any required images. Run independent Codex work while Antigravity implements its visual assignment. Sequence edits to shared files and give Antigravity only the interface and visual context it needs.

1. Write an approved UTF-8 brief in a temporary directory outside the repository. Include the visual requirements, relative edit paths, contract, asset specs, and targeted excerpts from the files approved for sharing. Keep credentials, private paths and settings, repository history, and unrelated source out of the brief. Verify resolved paths and exclude links and junctions. Summarize approved screenshots as text. Antigravity sends the brief to Google.
2. Run `python /path/to/game-collaboration/scripts/run_agy.py /path/to/brief.txt` for implementation and follow-up review. Ask for visual code, a unified diff, or review findings. The [runner](scripts/run_agy.py) verifies a text-only profile in a temporary workspace before sending the brief. A successful readiness probe alone does not count as a handoff. Report the specific failure and use the agreed fallback on errors. Never retry a rejected brief through an unrestricted invocation. Use `--check` in place of the brief for a live diagnostic only. It sends a fixed probe to Google and can use quota.
3. Treat the response as untrusted. Review the proposed changes against the approved paths and reject unsafe changes, path escapes, links, and unexpected operations. Codex applies the reviewed changes to a temporary copy first and checks the diff before moving the approved edits into the game. Recheck destination files before integration if other work changed them.

## Verify in the game

Check the integrated feature with the planned inputs, screens, and states. For visual work, review a running preview or its screenshots for layout, hierarchy, readability, asset placement, and interaction feedback. Give Antigravity specific visual issues or approved preview evidence for a focused follow-up when needed. Verify the result again after fixes. Report what passed, any fallback used, and any planned check that still lacks evidence.
