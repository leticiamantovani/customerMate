# app/agents/judge.py
#
# The LLM-as-judge node is the quality gate between the subgraph response and
# the customer. Its job is to catch hallucinations, tone mismatches, and
# incomplete answers BEFORE they are sent.
#
# If the response is rejected, the judge injects structured feedback into the
# state and the graph loops back to the orchestrator for a retry.
# After settings.judge_max_retries rejections, it sets should_escalate = True
# and the graph routes to escalation instead of retrying again.

import json

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from app.agents.state import AgentState
from app.config import settings

_llm = ChatOpenAI(model=settings.openai_model, temperature=0)

JUDGE_PROMPT_TEMPLATE = """\
You are a quality evaluator for a customer support AI.

Original customer message: {original_message}
Brand tone profile: {tone_profile}
Generated response: {response}

Evaluate strictly:
1. Does it fully answer the customer's question?
2. Does it match the brand tone?
3. Does it contain any invented information?
4. Is the length appropriate (not too short, not too long)?

Return JSON only — no markdown, no explanation:
{{"approved": true | false, "feedback": "specific reason if rejected, null if approved"}}
"""


async def judge_node(state: AgentState) -> AgentState:
    # TODO: build the judge prompt using JUDGE_PROMPT_TEMPLATE.format(...)
    #   Pass:
    #   - original_message = state["message"]
    #   - tone_profile = state["client_config"].get("tone", "friendly")
    #   - response = state["subgraph_response"]

    # TODO: call _llm.ainvoke([HumanMessage(content=prompt)]) and await it

    # TODO: parse the JSON from response.content using json.loads()
    #   Expected shape: {"approved": bool, "feedback": str | None}
    #   If JSON parsing fails, default to approved=False, feedback="Parse error"

    # TODO: if verdict["approved"] is True:
    #   - set state["judge_approved"] = True
    #   - set state["final_response"] = state["subgraph_response"]
    #   - return the updated state

    # TODO: if verdict["approved"] is False AND state["retry_count"] < settings.judge_max_retries:
    #   - set state["judge_approved"] = False
    #   - set state["judge_feedback"] = verdict["feedback"]
    #   - increment state["retry_count"] by 1
    #   - return the updated state (graph will route back to orchestrator)

    # TODO: if verdict["approved"] is False AND state["retry_count"] >= settings.judge_max_retries:
    #   - set state["should_escalate"] = True
    #   - do NOT set final_response (escalation node will handle notification)
    #   - return the updated state

    ...


def route_after_judge(state: AgentState) -> str:
    # TODO: if state["should_escalate"] is True → return "escalation"
    # TODO: if state["judge_approved"] is True  → return "send_response"
    # TODO: otherwise                           → return "orchestrator"
    #   (graph retries with judge_feedback injected into orchestrator prompt)
    ...
