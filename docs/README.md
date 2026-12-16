# Project docs

Docs for the swap-ratio valuation agent, grouped into six sections. Start with Product if you are new to the project.

| Section | What goes here | Start with |
|---|---|---|
| [Product](product/) | Who the agent is for, the problem, scope and non-goals | [product/overview.md](product/overview.md) |
| [Design](design/) | How the agent behaves, AI weights and fairness review, the web app screens | [design/agent-layer.md](design/agent-layer.md), [design/ai-weights-and-fairness.md](design/ai-weights-and-fairness.md), [design/web-app-screens.md](design/web-app-screens.md), [design/lovable-prompt.md](design/lovable-prompt.md) |
| [Architecture](architecture/) | How the code is put together and how data flows through it | [architecture/overview.md](architecture/overview.md) |
| [Engineering](engineering/) | Setup, running, testing, valuation rules, coding conventions | [engineering/README.md](engineering/README.md) |
| [Planning](planning/) | Milestones and what is next | [planning/roadmap.md](planning/roadmap.md) |
| [Decisions](decisions/) | Architecture decision records (ADRs): why we chose what we chose | [decisions/README.md](decisions/README.md) |

Other files:

- [valuation-rules.md](valuation-rules.md): the FAC 112 rules the code follows. It stays at this path because the code and tests link to it; Engineering links to it.
- [../LOG.md](../LOG.md): team session log.
- [../ideas.md](../ideas.md): the four original idea cards.

## Writing docs

- One topic per file, in the section it belongs to. Link instead of copying.
- When the team makes a choice someone may later ask "why?" about, add an ADR in `decisions/` (copy [the template](decisions/0000-template.md)).
- Mark anything not yet agreed by the team as **Proposed**.
