import { Router, type Request, type Response, type NextFunction } from "express";
import { z } from "zod";
import { requireAuth } from "../middleware/auth.js";
import { query, withTransaction } from "../db/pool.js";
import { calculateOrderTotals, type PricedLine } from "../services/pricing.js";
import { reserveInventory } from "../services/inventory.js";
import { authorizePayment, capturePayment } from "../services/payments.js";
import { events } from "../events/bus.js";
import { HttpError } from "../middleware/error.js";

export const checkoutRouter = Router();

const QuoteSchema = z.object({
  cart_id: z.string().uuid(),
  shipping_address_id: z.string().uuid(),
  // TODO(loyalty): accept an optional `redeem_points` field here so the
  // quote endpoint can preview the discount before placing the order.
});

const PlaceSchema = QuoteSchema.extend({
  payment_method_id: z.string().min(1),
  billing_address_id: z.string().uuid(),
});

async function loadPricedLines(cartId: string): Promise<PricedLine[]> {
  const { rows } = await query<PricedLine>(
    `SELECT ci.variant_id, ci.quantity, ci.unit_price_cents,
            v.sku, p.title
       FROM cart_items ci
       JOIN product_variants v ON v.id = ci.variant_id
       JOIN products p ON p.id = v.product_id
      WHERE ci.cart_id = $1`,
    [cartId],
  );
  if (rows.length === 0) {
    throw new HttpError(400, "empty_cart", "Cart has no items");
  }
  return rows;
}

checkoutRouter.post(
  "/quote",
  requireAuth,
  async (req: Request, res: Response, next: NextFunction) => {
    try {
      const body = QuoteSchema.parse(req.body);
      const lines = await loadPricedLines(body.cart_id);
      const totals = await calculateOrderTotals(lines, body.shipping_address_id);
      // TODO(loyalty): apply points discount here once the redemption service
      // is available. The discount should be returned as a separate field
      // on the quote response so the UI can show the breakdown.
      res.json({ ...totals, lines });
    } catch (err) {
      next(err);
    }
  },
);

checkoutRouter.post(
  "/place",
  requireAuth,
  async (req: Request, res: Response, next: NextFunction) => {
    try {
      const body = PlaceSchema.parse(req.body);
      const userId = req.user!.id;
      const lines = await loadPricedLines(body.cart_id);
      const totals = await calculateOrderTotals(lines, body.shipping_address_id);

      // TODO(loyalty): subtract redeemed points discount from totals.total_cents
      // and persist the redemption against the order in the same transaction
      // to keep the ledger consistent if the payment authorization fails.

      const order = await withTransaction(async (client) => {
        const { rows } = await client.query<{ id: string }>(
          `INSERT INTO orders
             (user_id, cart_id, status, subtotal_cents, tax_cents, shipping_cents,
              discount_cents, total_cents, currency, shipping_address_id, billing_address_id)
           VALUES ($1, $2, 'pending', $3, $4, $5, $6, $7, $8, $9, $10)
           RETURNING id`,
          [
            userId,
            body.cart_id,
            totals.subtotal_cents,
            totals.tax_cents,
            totals.shipping_cents,
            totals.discount_cents,
            totals.total_cents,
            totals.currency,
            body.shipping_address_id,
            body.billing_address_id,
          ],
        );
        const orderId = rows[0].id;

        for (const line of lines) {
          await client.query(
            `INSERT INTO order_items
               (order_id, variant_id, sku_snapshot, title_snapshot,
                quantity, unit_price_cents, line_total_cents)
             VALUES ($1, $2, $3, $4, $5, $6, $7)`,
            [
              orderId,
              line.variant_id,
              line.sku,
              line.title,
              line.quantity,
              line.unit_price_cents,
              line.unit_price_cents * line.quantity,
            ],
          );
        }
        await client.query(`UPDATE carts SET status = 'converted' WHERE id = $1`, [body.cart_id]);
        return { id: orderId };
      });

      await reserveInventory(lines);
      const auth = await authorizePayment({
        orderId: order.id,
        amountCents: totals.total_cents,
        currency: totals.currency,
        paymentMethodId: body.payment_method_id,
      });
      await capturePayment(auth);

      events.emit("order.placed", { orderId: order.id, userId, total: totals.total_cents });

      res.status(201).json({ order_id: order.id, status: "paid", totals });
    } catch (err) {
      next(err);
    }
  },
);
