# specs/

Every feature in this project gets a folder here, named with a number and a short name, for example
`001-first-feature/`. Spec Kit creates the folder and fills it in step by step:

- `spec.md` says what the feature is for and how we will know it works, including the eval cases that
  define "done".
- `plan.md` says how it will be built.
- `tasks.md` is the ordered list of work, and `/speckit.implement` follows it.

The project principles that every spec is checked against are in `.specify/memory/constitution.md`.

## Using Spec Kit here

Install the Spec Kit command line (`specify`) and run `specify init --here` once in this repository,
choosing the agent you use when it asks. It adds the agent's commands and the templates Spec Kit
works from. Read the diff before you commit it, and keep this project's constitution if the command
offers to replace it.

For each feature, run the commands in this order. Depending on your agent they are written
`/speckit.specify` or `/speckit-specify`:

1. `specify` turns the owner's request into `spec.md`. The owner approves it before anything else
   happens, and its success criteria name the eval cases.
2. `plan` writes the technical plan, and `tasks` breaks it into ordered work.
3. `analyze` checks that the spec, plan and tasks agree, and that each AI eval scores the code path
   the product ships. Fix what it finds at the source before moving on.
4. `implement` builds the feature, and the pull request links the feature's folder here.

If the spec has to change while the work is underway, that is a scope change and goes to the owner
as a decision card. The full rule is in `.kit/template/standards/rules/specs-and-evals.md`.
