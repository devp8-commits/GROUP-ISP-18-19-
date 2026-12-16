# 0002. Python standard library only for the engine

- **Status:** Accepted; amended by [ADR 0006](0006-excel-uploads-with-openpyxl.md) (openpyxl for Excel uploads)
- **Date:** 2026-12-15
- **Deciders:** the team

## Context

In session 1 we lost time setting up Git, the GitHub CLI and Python on four laptops. The engine's maths (weighted averages, discounting, medians) does not need numerical libraries.

## Decision

The valuation engine and its tests use only the Python standard library (`json`, `csv`, `statistics`, `unittest`). Python 3.9 or later.

## Options considered

- **pandas / numpy:** convenient for tables, but adds installs and version problems for little gain at this size.
- **pytest:** nicer output, but `unittest` is built in.
- **Standard library only:** chosen.

## Consequences

- Anyone can run `python main.py` and the tests straight after cloning.
- Reading Excel files (roadmap item 5) will need either a package such as `openpyxl` or a CSV export step. That choice needs its own ADR.
- The agent layer will need an LLM SDK; that dependency stays in the agent layer, not the engine.
