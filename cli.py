"""Simple REPL chat interface for the recruiting agent."""
import uuid

from langchain_core.messages import AIMessage, HumanMessage

from matching_agent import app

_ADVANCING_INTENTS = {"REFINE", "ADVANCE_ROUND", "FINAL"}


def _initial_state(jd_text: str) -> dict:
    return {
        "messages": [],
        "job_description": jd_text,
        "requirements": {},
        "candidate_pool": [],
        "shortlist": [],
        "round": "initial",
        "comparison_result": None,
        "pending_feedback": None,
        "report": None,
        "recommendation": None,
        "history_of_changes": [],
        "next_action": None,
    }


def _print_new_ai_messages(state: dict, already_seen: int) -> int:
    messages = state.get("messages", [])
    for m in messages[already_seen:]:
        if isinstance(m, AIMessage):
            print(f"\nAgent: {m.content}")
    return len(messages)


def run_cli():
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 50}

    jd_path = input(
        "Path to job description file [sample_data/job_description.txt]: "
    ).strip() or "sample_data/job_description.txt"
    with open(jd_path, "r", encoding="utf-8") as f:
        jd_text = f.read()

    print("\nRunning initial screening...\n")
    state = app.invoke(_initial_state(jd_text), config=config)
    print(state.get("report") or "(no report generated)")
    seen = len(state.get("messages", []))

    while True:
        user_input = input("\nYou: ").strip()
        if not user_input:
            continue
        if user_input.lower() in {"quit", "exit"}:
            print("Agent: Goodbye!")
            break

        app.update_state(config, {"messages": [HumanMessage(content=user_input)]})
        state = app.invoke(None, config=config)
        seen = _print_new_ai_messages(state, seen)

        if state.get("report") and state.get("next_action") in _ADVANCING_INTENTS:
            print("\n" + state["report"])

        if state.get("recommendation") and state.get("round") == "final":
            print("\nFinal recommendation:")
            for filename, rec in state["recommendation"].items():
                print(f"- {filename}: {rec}")

        if state.get("next_action") == "END":
            print("Agent: Ending the session. Goodbye!")
            break


if __name__ == "__main__":
    run_cli()
