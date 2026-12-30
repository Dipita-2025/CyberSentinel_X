
import asyncio
import logging


from .communication.websocket_client import agent_websocket_client


logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    )
)

logger = logging.getLogger("cybersentinel.agent")


async def run_agent():

    logger.info(
        "Starting CyberSentinel Endpoint Agent."
    )

    websocket_task = asyncio.create_task(
        agent_websocket_client.start(),
        name="backend-websocket"
    )

    try:

        await websocket_task

    except asyncio.CancelledError:

        logger.info(
            "Agent shutdown requested."
        )

        raise

    finally:

        await agent_websocket_client.stop()

        if not websocket_task.done():
            websocket_task.cancel()

        await asyncio.gather(
            websocket_task,
            return_exceptions=True
        )

        logger.info(
            "CyberSentinel Endpoint Agent stopped."
        )


def main():

    try:

        asyncio.run(run_agent())

    except KeyboardInterrupt:

        logger.info(
            "Agent stopped by user."
        )


if __name__ == "__main__":

    main()
