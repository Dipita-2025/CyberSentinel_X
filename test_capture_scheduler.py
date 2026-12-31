import asyncio

from endpoint_agent.assessment.capture_scheduler import (
    capture_scheduler,
)


async def main():
    first = await capture_scheduler.request_assessment()
    second = await capture_scheduler.request_assessment()

    print("First assessment:")
    print("Status:", first["status"])
    print("Flow count:", first.get("flow_count", 0))

    print("\nSecond assessment:")
    print("Status:", second["status"])
    print("Flow count:", second.get("flow_count", 0))

    print("\nSame network version:",
          first["network_version"] == second["network_version"])


if __name__ == "__main__":
    asyncio.run(main())