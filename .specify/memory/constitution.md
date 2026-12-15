# Swap-Ratio Valuation Agent Constitution

Project: AI agent and app that helps a registered valuer (IBBI, Section 247 Companies Act 2013) prepare a share swap-ratio valuation for an Indian merger. Course: Reimagining Finance with Agentic AI (Ahmedabad University).

## Core Principles

### I. A Person Decides and Signs
The AI never signs, approves or submits a valuation report. The registered valuer chooses the method weights and key assumptions, reviews every section of the draft, and signs. The product records the valuer's name and registration number as typed input, and every approval is logged with a time stamp. Any feature that removes a human decision needs a new decision record and sponsor approval before it is built.

### II. Code Computes Numbers; the Agent Explains Them
Every number in a valuation (values, swap ratio, sensitivity, checks) is computed by deterministic, tested code. The agent may explain, compare and draft text, but it must not produce a figure that is not in the engine's output. A guard checks every number in a draft against engine output and blocks the draft when one is unknown.

### III. Spec First, Test Proven
No feature is built before its specification is written and approved. Each functional requirement has a number (FR-###) and at least one test that proves it (T-###). A feature is done only when its tests pass. Tests are written from the specification, and an AI change may never weaken a test to make it pass.

### IV. Traceable Evidence
Every input carries its source (file name, row, date, or the public URL it came from). Every output cites the inputs and method that produced it. Assumptions are written down where they are used, not hidden in code. Where data is missing, the system stops and asks; it never fills a gap silently.

### V. Synthetic and Public Data Only
The repository is public. Use only synthetic data, instructor-provided mock data, or public information with a source. Never commit real customer data, confidential company data, passwords, API keys or tokens. Keys live only in `.env`, which is never committed. Gitleaks must pass before each release.

### VI. Reviewable by Its Authors
Each team member must be able to explain what each part of the system does and how to check that it works, even when the AI wrote the code. Every AI-made change is read before it is accepted and tested before it is merged. Python is used only as far as needed to read and check the code.

## Scope and Constraints

- **In scope (MVP):** one merger; two companies (A listed, B unlisted); four valuation methods (DCF, comparable multiples, net asset value, market price); weight sensitivity; consistency checks; a draft report with a source appendix; valuer approve or override; audit log.
- **Out of scope:** real company data; live MCA, NSE or BSE feeds; NCLT filing; fairness opinions; tax or FEMA valuations; production use with real clients.
- **Regulatory frame:** IBBI valuer rules (Section 247), Sections 230–232 for schemes of merger, ICAI valuation standards (IVS 103). Rules that may change (the RVO capital rule, SEBI's informal guidance, the Corporate Laws (Amendment) Bill 2026) are kept in a configuration file with source and date, and re-checked before each demo.

## Technology Stack

The course stack, unless a decision record replaces a part:
- Claude Code for coding; GitHub Spec Kit for specifications, plans and tasks.
- Python with Pydantic models for the valuation engine; FastAPI for the API.
- React, Vite, Tailwind CSS and shadcn/ui for the interface.
- Supabase (Postgres and pgvector) for data, logins and the audit log; Vercel for hosting.
- Docling to read PDFs; Presidio to hide personal data (PAN, Aadhaar, GSTIN) before any AI call.
- FastMCP for tools; promptfoo for agent evaluations; Langfuse for tracing and spending caps; PostHog for usage analytics.
- GitHub Actions for tests on every change; Gitleaks for secret scanning.

## Development Workflow

- Work on a branch per feature (`feature/short-name`). `main` is protected from session 7: changes merge only through a reviewed pull request with passing tests.
- Each session's version is committed, pushed and tagged `session-NN`.
- A decision that changes the product, the stack, the data or the rules is written as a numbered record in `decisions/` before the code changes.
- Each afternoon, the team fills in its entry in `LOG.md`.

## Governance

This constitution overrides other practices. A change to a Core Principle needs a decision record, the agreement of all team members, and the professor's approval. Each pull request must check that it follows these principles. Runtime guidance for the AI coding assistant is in `CLAUDE.md`.

**Version**: 1.0.0 | **Ratified**: 2026-12-15 (team draft, pending team agreement and professor review) | **Last Amended**: 2026-12-15
