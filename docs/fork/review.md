# Reviews in this fork

Upstream reviews every section with GPT-6.3 Astra through the Codex CLI, pinned in `.conclave/reviewers.toml`, and `scripts/todo-graph.py stamp` accepts a section only with a review receipt that matches that pin (`receipt_ok` in `scripts/lib/todo_graph.py`). The pin also refuses a reviewer from the writer's own model family: a section Claude writes is reviewed by Codex or by Antigravity, never by Claude.

Neither the Codex CLI nor Antigravity is installed on this machine, so no section written here can be stamped yet.

## Until a reviewer is installed

- Build and test sections as usual, with the targeted tests `AGENTS.md` asks for and a full Build on the fork's CI.
- Review each finished section with Claude Code's `/code-review` at high effort on the section's commits. Record it in the section's file under `docs/reviews/` with a heading that says what it was: `## Interim review: Claude code-review (not the pinned reviewer)`, followed by the candidate SHA, the effort and every finding with what was done about it.
- Leave the section unstamped. An interim review is evidence for the owner, not a stamp, and the stamp command refuses it.
- Do not edit `.conclave/reviewers.toml` on the fork's `main`: it would conflict on every sync, and it cannot make a Claude review count for a Claude-written section.

## To stamp sections here

Install one of the two pinned-family CLIs and sign in with its own account:

- Codex CLI with access to `gpt-6.3-astra` (OpenAI account). This matches upstream exactly.
- Antigravity CLI (`agy`, Google account), then add a route for it in a fork-only copy of the pin.

Then re-run the review of each interim-reviewed section through `scripts/review-dispatch.py`, as the `independent-review` skill describes, and stamp it.
