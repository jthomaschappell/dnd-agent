# D&D Dungeon Master Agent — Context

This repository centers on a **D&D 5e Dungeon Master agent**: a conversational AI that runs sessions with accurate dice and math (via tools), persistent in-session game state, rules grounded in the SRD through RAG, and optional web lookup for edge cases. The stack is built around **LangChain** orchestration so narration stays separate from verifiable mechanics.

The documents below live in this folder for demos, planning, and onboarding.

---

## Contents

| Document | Description |
|----------|-------------|
| [Product requirements (PRD)](prd.md) | Draft product spec: goals, non-negotiables (LangChain, calculator, Tavily, RAG, custom tools), functional requirements for state, combat, dice, and narration. |
| [Design system](DESIGN.md) | "The Alchemist's Ledger": UI creative direction, color and surface hierarchy, typography, motion, and component patterns for the agent's interface. |
| [Demo script](demo.md) | Human-readable live demo walkthrough: narrator vs. player lines, example tool traces, and presenter notes (~8–10 minutes). |
