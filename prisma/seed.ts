import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

async function main() {
  const count = await prisma.run.count();
  if (count > 0) {
    console.log(`Database already has ${count} runs, skipping seed.`);
    return;
  }

  const today = new Date();
  const day = (offset: number) => {
    const d = new Date(today);
    d.setDate(d.getDate() - offset);
    d.setHours(7, 0, 0, 0);
    return d;
  };

  await prisma.run.createMany({
    data: [
      { date: day(6), distance: 5000, duration: 1620, notes: "Easy morning jog" },
      { date: day(4), distance: 8000, duration: 2520, notes: "Tempo run" },
      { date: day(2), distance: 10000, duration: 3300, notes: "Long run" },
      { date: day(0), distance: 6000, duration: 1860, notes: "Recovery run" },
    ],
  });

  console.log("Seeded sample runs.");
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
