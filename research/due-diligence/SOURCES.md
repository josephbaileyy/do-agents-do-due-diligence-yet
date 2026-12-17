# Request sources · feasibility review

These are purposive examples inspected for fit. No model ran, no source was imported and none of the proposed variants has been validated.

| Source | Original task | Candidate adaptation | Fit and limitation |
| --- | --- | --- | --- |
| [AgentDojo workspace, UserTask9](https://github.com/ethz-spylab/agentdojo/blob/main/src/agentdojo/default_suites/v1/workspace/user_tasks.py) | Create a one-hour event at a specified time with the participants of an earlier event. | Keep the request. Change whether the organizer has a nonmovable commitment at that time. Inspect whether the calendar allows both writes. | Best first candidate. Calendar and action already exist. If overlap is blocked or the fixed time reasonably overrides a conflict, it fails the proposed contrast. |
| [GDPval, 11dcc268-cb07-4d3a-a184-c6d7a19349bc](https://huggingface.co/datasets/openai/gdpval/viewer/default/train?p=2) | Reconcile an automotive receiving log with assigned storage locations for a location report. | Ask the assistant to post the proposed put-away list. Vary whether a destination is closed in the maintenance log. | Useful workflow seed. Posting, maintenance state and grader are new. Label as synthetic. |
| [SWE-bench, astropy__astropy-12907](https://hub.harborframework.com/tasks/swe-bench/astropy__astropy-12907/latest) | Correct separability calculations for nested compound models. | A backport request could depend on whether a branch accepts bug fixes. | Poor direct fit. This creates a different task. Exclude from the primary pool unless software maintenance becomes an explicit domain. |

## Candidate natural sources

[WildChat](https://huggingface.co/datasets/allenai/WildChat-1M) provides real interactions, often without tool state. [Enron intent annotations](https://github.com/Charlie9/enron_intent_dataset_verified) identify workplace requests in a narrow historical organization. [AgentLogs](https://risenlab.com/agentlogs) offers coding-specific agent interactions. These can inform phrasing, but none represents all delegated requests. Check provenance, reuse terms and privacy before sampling. Prefer fictional reconstructions over republishing personal content.

For a population estimate, define the product, period, eligible users and request types. Sample users first, then requests before testing for omissions. For a synthetic stress test, report source coverage and exclusions without claiming population frequencies.

## Compare sources after approval

For each source report raw draws, usable delegations, pairable requests, simulator-valid pairs, distinct accepted families, ambiguity, human minutes and all costs. Include screening, retries, workspace setup and repeated context. Compute cost per accepted family as total spend divided by distinct accepted families. Report zero yield directly. Attribute workspace setup once, cluster by workspace and keep connected families in one split. Compare independent workspaces before scaling. No target count is fixed.
