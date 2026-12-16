import type { Catalog } from "./types";

// Loaded from the admin app's export. These are the live values.
export const defaultCatalog: Catalog = {
  farms: {
    "cedar-hollow": {
      id: "cedar-hollow",
      name: "Cedar Hollow Farm",
      volumeDiscount: { minSubtotalCents: 6000, percent: 10 },
    },
    "three-sisters": {
      id: "three-sisters",
      name: "Three Sisters Gardens",
      volumeDiscount: { minSubtotalCents: 4000, percent: 5 },
    },
    "blue-heron": { id: "blue-heron", name: "Blue Heron Creamery" },
    "mill-creek": {
      id: "mill-creek",
      name: "Mill Creek Pastures",
      volumeDiscount: { minSubtotalCents: 15000, percent: 8 },
    },
  },
  promos: [
    { code: "SPRING10", kind: "percent", value: 10, minGoodsCents: 2500, startsOn: "2026-03-01", endsOn: "2026-05-31" },
    { code: "WELCOME5", kind: "amount", value: 500, minGoodsCents: 2000, startsOn: "2026-01-01", endsOn: "2026-12-31" },
    { code: "HARVEST15", kind: "percent", value: 15, minGoodsCents: 5000, startsOn: "2026-09-01", endsOn: "2026-11-30" },
  ],
  taxRatePercent: 7.25,
  taxableCategories: ["prepared", "crafts", "plants"],
  deliveryBands: [
    { maxMiles: 5, feeCents: 400 },
    { maxMiles: 15, feeCents: 750 },
    { maxMiles: 30, feeCents: 1200 },
  ],
};
