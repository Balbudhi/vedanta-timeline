# Reader run recovery — 2026-08-31

The preceding parent turn ended at 2026-08-31 07:55:41 UTC (00:55:41
America/Los_Angeles) with `codex_error_info: server_overloaded` and the message
“Selected model is at capacity. Please try a different model.”

The actual turn context and runtime log both identify `gpt-5.6-sol`, reasoning
`high`, provider `openai`. This is not an invalid-model error. The response's
usage metadata reported 29% of the active primary allowance used, not an
exhausted allowance. The precise service-side scheduling cause is not exposed
by the available records; no broader outage claim is made.

The user's next turn resumed successfully on the same model and reasoning
setting at 15:14:26 UTC. No configuration change, model fallback, API credential
change, usage reset, repository rollback, or duplicate production batch was
needed. The current linguistic and compiler workers are configured as
`gpt-5.6-terra` / `high`; the failed request was the parent Sol request.

Evidence: the app's read-thread failure record, the local rollout's matching
`turn_context` and terminal `task_complete` event, and the corresponding runtime
log. Authentication headers and other sensitive log content are intentionally
not copied here.

Recovery checkpoint: accepted-unit replay, 16 intentional-corruption checks,
shared word-card regressions, and `git diff --check` pass. Full-reader content
approval remains open. The two name-1 inline quotations are still candidates
awaiting independent review and are not in the public reader.
