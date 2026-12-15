# Agent Framework skills

[Agent with skills](1-agent-with-skills.ipynb) uses a bundled credit calculator and a code-defined transaction screen on synthetic Contoso Bank inputs. Skills are Preview. The lesson follows the [1.27 script approval sample](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/02-agents/skills/script_approval/script_approval.py).

Run the notebook in Python 3.13 with the repository's pinned requirements, the `agentic-ai-immersion` kernel and `az login`. Set `FOUNDRY_PROJECT_ENDPOINT` and `FOUNDRY_MODEL` in the repository-root `.env`.

The first run leaves the `SkillsProvider` approval defaults intact. The host prints each request and sends an explicit `to_function_approval_response`. The decisions are a scripted demonstration for the exact bundled tools, not evidence that a person clicked Approve.

The next runs set `disable_load_skill_approval=True` and `disable_read_skill_resource_approval=True` for the trusted local source. `disable_run_skill_script_approval=False` keeps script approval enabled. The file script runner accepts only the checked-in credit calculator, validates its numeric arguments and executes Python without a shell. See [the auto-approval sample](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/02-agents/skills/skills_auto_approval/skills_auto_approval.py) for the flag semantics.

| Source | Contents |
|---|---|
| `fsi-skills/credit-risk-calculator` | `SKILL.md` and `scripts/calculate_risk.py` |
| `fsi-skills/compliance-checker` | `SKILL.md` and reference material |
| `InlineSkill` in the notebook | Synthetic transaction threshold and `screen_transaction` script |

`FileSkillsSource` and `InMemorySkillsSource` are combined through `AggregatingSkillsSource` and `DeduplicatingSkillsSource`. The Validate cell checks actual script invocations and approvals for the code, file and combined paths. No cloud data resource is created; Cleanup closes the credential and clears the synthetic in-memory logs.

These fictional calculators are teaching examples, not lending or regulatory decisions. The [T1-10 guide](../../website/docs/workshop-guide/01-build-agents-and-tools/T1-10.md) includes this skills lesson with the Agent Framework agent exercises.
