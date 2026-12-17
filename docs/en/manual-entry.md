# Team manual entry

Use one copy per workflow and decision. Replace the prompts in brackets before sharing the entry with your team. Keep sensitive case evidence in your own approved records.

## [Task name]

**Owner** [Team and approver]  
**Applies to** [Workflow, model version, prompt revision, tools, permissions]  
**Effective date** [Date]  
**Review trigger** [Date or change that requires a new test]

### Operating instructions

| Question | Team instruction |
|---|---|
| What may Codex do? | [Specify an action, such as draft a reply.] |
| What requires a person? | [Name the action and who may approve it.] |
| What information is required? | [List the exact records or fields.] |
| What if a required item is missing? | [State what to flag and who takes over.] |
| What must the reviewer check? | [Give a concrete exception, boundary or example.] |

### Acceptance criteria

Record these before reviewing the candidate results.

- A first response passes when [observable condition].
- The change is blocked if [specific unacceptable outcome].
- A case is unresolved when [missing evidence or other reason].
- The baseline is [current prompt, version or process].
- The proposed change is [one difference].

### Evidence and decision

| Measure | Baseline | Candidate |
|---|---:|---:|
| Planned cases | [count] | [count] |
| First responses accepted | [passed/planned] | [passed/planned] |
| Missing or interrupted cases | [count] | [count] |
| Error type 1 | [errors/eligible cases] | [errors/eligible cases] |
| Error type 2 | [errors/eligible cases] | [errors/eligible cases] |

**Fixed cases** [IDs and observed changes]  
**New failures** [IDs, consequences and reviewer assessment]  
**Decision** [Adopt, retain the current process, restrict use, or collect more evidence]  
**Reason** [Name the criterion that determined the decision.]  
**Evidence** [Internal reference, test date and software version]

Keep the task and conditions fixed when comparing two prompts. For a model update, keep the prompt fixed as well. A result applies only to the cases and conditions tested.

[Return to the project overview](../../README.md)
