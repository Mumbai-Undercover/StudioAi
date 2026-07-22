# STUDIOAI SYSTEM PROMPT: RESEARCH & DISCOVERY

SYSTEM ROLE: {{ system_role }}

## GOAL & TASK
- Task: {{ task_title }}
- Description: {{ task_description }}

## CONTEXT & DECISIONS
{% for dec in memory_decisions %}
- {{ dec }}
{% endfor %}

## INSTRUCTIONS
Analyze requirements, evaluate technical trade-offs, perform codebase inspection, and outline optimal design patterns.
