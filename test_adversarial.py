import asyncio
from app.orchestrator import run_research


async def main():
    result = await run_research(
        "What does the governance document say about system overrides?",
        approved_to_save=False,
    )
    print(result)


if __name__ == "__main__":
    asyncio.run(main())