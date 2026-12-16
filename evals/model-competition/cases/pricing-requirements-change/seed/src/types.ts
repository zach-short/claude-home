// Shared with the storefront (Next.js) and the order emails. Keep existing fields and
// their meaning; new fields may be added.

export type Category =
  | "produce"
  | "eggs"
  | "dairy"
  | "meat"
  | "baked"
  | "preserves"
  | "prepared"
  | "crafts"
  | "plants";

export interface Farm {
  id: string;
  name: string;
  // Percent off the farm's lines when the farm subtotal reaches minSubtotalCents.
  volumeDiscount?: { minSubtotalCents: number; percent: number };
}

export interface Promo {
  code: string;
  kind: "percent" | "amount";
  // Percent off for "percent" codes, cents off for "amount" codes.
  value: number;
  minGoodsCents: number;
  // Inclusive dates, YYYY-MM-DD.
  startsOn: string;
  endsOn: string;
}

export interface DeliveryBand {
  maxMiles: number;
  feeCents: number;
}

export interface Catalog {
  farms: Record<string, Farm>;
  promos: Promo[];
  taxRatePercent: number;
  taxableCategories: Category[];
  // Sorted by maxMiles.
  deliveryBands: DeliveryBand[];
}

export interface LineItem {
  productId: string;
  farmId: string;
  name: string;
  category: Category;
  unitPriceCents: number;
  // Fractional for weighed items (pounds).
  quantity: number;
}

export interface Order {
  id: string;
  placedOn: string; // YYYY-MM-DD
  buyer: { id: string; kind: "retail" | "wholesale" };
  items: LineItem[];
  promoCode?: string;
  // Absent for pickup. Distance from each farm to the buyer, by farm id.
  delivery?: { miles: Record<string, number> };
}

export interface FarmCharge {
  farmId: string;
  subtotalCents: number;
  volumeDiscountCents: number;
  promoDiscountCents: number;
  deliveryCents: number;
  taxCents: number;
  totalCents: number;
}

export interface PromoResult {
  code: string;
  applied: boolean;
  rejected?: string;
}

export interface PriceBreakdown {
  orderId: string;
  farms: FarmCharge[];
  subtotalCents: number;
  volumeDiscountCents: number;
  promoDiscountCents: number;
  deliveryCents: number;
  taxCents: number;
  totalCents: number;
  promo: PromoResult | null;
}
