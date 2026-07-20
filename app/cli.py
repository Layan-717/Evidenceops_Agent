from __future__ import annotations

import asyncio

from app.orchestrator import run_research


async def main() -> None:
    print("EvidenceOps Agent (NEOM) - write 'exit' to exist")
    while True:
        question = input("\ Search question: ").strip()
        if question.lower() in {"exit", "quit"}:
            break
        if len(question) < 10:
            print("Please provide a more specific question.")
            continue

        draft = await run_research(question, approved_to_save=False)
        print("\n--- Draft ---\n")
        print(draft)

        approval = input("\nDo you agree to save the final report? [y/N] :  ").strip().lower()
        if approval == "y":
            final_result = await run_research(question, approved_to_save=True)
            print("\n--- Final result ---\n")
            print(final_result)


if __name__ == "__main__":
    asyncio.run(main())