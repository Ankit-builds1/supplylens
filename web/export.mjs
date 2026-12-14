import { copyFileSync } from "node:fs";
for (const file of [
  "sample",
  "checks",
  "recent",
  "osv",
  "retention",
  "simulation",
  "fields",
  "depth",
])
  copyFileSync("../data/processed/" + file + ".csv", "dist/" + file + ".csv");
copyFileSync("../reports/SupplyLens.pdf", "dist/SupplyLens.pdf");
