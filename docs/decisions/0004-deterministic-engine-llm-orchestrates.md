# 0004. Deterministic engine; the LLM orchestrates and never calculates

- **Status:** Proposed
- **Date:** 2026-12-16
- **Deciders:** to be agreed by the team

## Context

The report feeds a share exchange ratio that shareholders and NCLT may question. LLMs can make arithmetic mistakes or state numbers that sound right but are not. Every number in the report must be traceable.

## Decision

All calculations stay in the plain Python engine in `src/`. The LLM agent calls engine functions as tools, explains the results and writes narrative text. It does not compute or change numbers. A traceability check rejects any number in the LLM's text that does not match a tool output.

## Options considered

- **LLM does the whole valuation from the inputs:** least code, but untestable and untraceable.
- **LLM writes code to compute the valuation each run:** flexible, but results vary run to run and are hard to review.
- **Fixed engine, LLM as orchestrator:** chosen. Numbers are tested once; the LLM adds explanation and workflow.

## Consequences

- The existing 43 tests keep guarding the numbers.
- Engine functions need tool wrappers with clear inputs and outputs (roadmap item 2).
- We must build the traceability check (roadmap item 4).
- Design details: [design/agent-layer.md](../design/agent-layer.md).
