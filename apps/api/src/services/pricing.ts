import { query } from "../db/pool.js";

export interface PricedLine {
  variant_id: string;
  sku: string;
  title: string;
  quantity: number;
  unit_price_cents: number;
}

export interface OrderTotals {
  subtotal_cents: number;
  tax_cents: number;
  shipping_cents: number;
  discount_cents: number;
  total_cents: number;
  currency: string;
}

// Pricing pipeline.
//
// The current pipeline is: subtotal -> shipping -> tax -> discount -> total.
// Loyalty discounts will plug in as a new step between tax and the existing
// discount stage (so points-based discounts stack with promo codes but never
// reduce the taxable base). See docs/specs/ for the in-progress design.
//
// TODO(loyalty): introduce applyLoyaltyDiscount(totals, redemption) and call
// it from calculateOrderTotals when the redemption context is available.
export async function calculateOrderTotals(
  lines: ReadonlyArray<PricedLine>,
  shippingAddressId: string,
): Promise<OrderTotals> {
  const subtotal = lines.reduce((acc, l) => acc + l.unit_price_cents * l.quantity, 0);

  const { rows } = await query<{ region: string; country: string }>(
    `SELECT region, country FROM addresses WHERE id = $1`,
    [shippingAddressId],
  );
  const region = rows[0]?.region ?? "NA";
  const taxRate = lookupTaxRate(region);

  const shipping = estimateShipping(lines);
  const tax = Math.round(subtotal * taxRate);
  const discount = 0; // promo-code discounts handled elsewhere
  const total = subtotal + shipping + tax - discount;

  return {
    subtotal_cents: subtotal,
    tax_cents: tax,
    shipping_cents: shipping,
    discount_cents: discount,
    total_cents: total,
    currency: "USD",
  };
}

function lookupTaxRate(region: string): number {
  // Simplified flat-rate lookup; production uses an external tax service.
  const table: Record<string, number> = {
    CA: 0.0875,
    NY: 0.08875,
    WA: 0.101,
    TX: 0.0825,
  };
  return table[region] ?? 0.07;
}

function estimateShipping(lines: ReadonlyArray<PricedLine>): number {
  const units = lines.reduce((acc, l) => acc + l.quantity, 0);
  if (units === 0) return 0;
  if (units <= 2) return 599;
  if (units <= 6) return 899;
  return 1299;
}
