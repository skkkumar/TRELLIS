---
name: cookbook-recipes
description: Use when building anything with the Claude API / Agent SDK / Managed Agents or a multi-agent pipeline (e.g. a headless asset factory, batch generation service, AI NPCs). Points to the right anthropics/claude-cookbooks recipe and to crewAI when a standalone crew runtime is wanted.
---

# Cookbook recipes (and when to use crewAI)

Clone once: `git clone --depth 1 https://github.com/anthropics/claude-cookbooks ~/src/claude-cookbooks`.
Read the notebook before writing the code; copy patterns, not boilerplate. Use the `claude-api` skill for
current model IDs and parameters — never from memory.

| Problem | Recipe |
|---|---|
| Generate → grade → retry loop (asset critic, level critic) | `patterns/agents/evaluator_optimizer.ipynb` |
| One planner splitting work across workers (batch 200 props) | `patterns/agents/orchestrator_workers.ipynb`, `async_multi_agent_orchestration.ipynb` |
| Teams under time/cost budgets | `patterns/agents/latency_multi_agent.ipynb` |
| Claude judging renders / screenshots | `multimodal/best_practices_for_vision.ipynb`, `multimodal/crop_tool.ipynb` |
| Writing our own Skills | `skills/notebooks/03_skills_custom_development.ipynb` |
| An agent running as a service (asset factory) | `claude_agent_sdk/` (07_Hosting_the_agent, 08_Dynamic_workflows) |
| Long-running hosted agents, human-in-the-loop gates, outcome graders | `managed_agents/` (CMA_verify_with_outcome_grader, CMA_gate_human_in_the_loop, CMA_plan_big_execute_small) |
| AI NPC dialogue with tools / memory | `tool_use/` (memory_cookbook, parallel_tools, extracting_structured_json) |
| Cost / latency | `cost_optimization/`, `latency_optimization/` |

## crewAI or Claude Code sub-agents?

- **Inside Claude Code** (default): use this plugin's sub-agents — they *are* the crew (manager = main session,
  roles = agents, tasks = plan steps). No extra framework.
- **Standalone always-on service** (nightly asset batches, a web endpoint for designers): compare the Agent SDK
  recipes above with crewAI (`crewAIInc/crewAI`: Agents with role/goal/backstory, Tasks, Crews, Flows,
  hierarchical manager process). Pick crewAI when you want its Flow/state model or non-Claude models in the mix;
  pick the Agent SDK when you want Claude Code's tools and skills (this plugin) running headless.
