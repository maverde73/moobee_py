import asyncio
from AI.hyde_generator.generator import HydeGeneratorUpdater


# ---------------------------------------------------------------------
# Main: esegue tutte le entità in sequenza
# ---------------------------------------------------------------------

async def main():
    for entity in ["subroles"]:
        runner = HydeGeneratorUpdater(entity)
        await runner.run()

if __name__ == "__main__":
    asyncio.run(main())