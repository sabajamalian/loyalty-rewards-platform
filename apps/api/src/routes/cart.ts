import { Router, type Request, type Response, type NextFunction } from "express";
import { z } from "zod";
import { requireAuth } from "../middleware/auth.js";
import { query, withTransaction } from "../db/pool.js";
import { HttpError } from "../middleware/error.js";

export const cartRouter = Router();

const AddItemSchema = z.object({
  sku: z.string().min(1),
  quantity: z.number().int().min(1).max(99),
});

const PatchItemSchema = z.object({
  quantity: z.number().int().min(0).max(99),
});

async function findOrCreateOpenCart(userId: string): Promise<string> {
  // TODO(loyalty): ensure cart fetch returns any pending loyalty redemption
  // intent so the storefront can render the points-applied state on reload.
  const existing = await query<{ id: string }>(
    `SELECT id FROM carts WHERE user_id = $1 AND status = 'open' ORDER BY updated_at DESC LIMIT 1`,
    [userId],
  );
  if (existing.rows[0]) return existing.rows[0].id;

  const created = await query<{ id: string }>(
    `INSERT INTO carts (user_id) VALUES ($1) RETURNING id`,
    [userId],
  );
  return created.rows[0].id;
}

cartRouter.get("/", requireAuth, async (req: Request, res: Response, next: NextFunction) => {
  try {
    const cartId = await findOrCreateOpenCart(req.user!.id);
    const { rows: items } = await query(
      `SELECT ci.id, ci.variant_id, ci.quantity, ci.unit_price_cents,
              v.sku, p.title
         FROM cart_items ci
         JOIN product_variants v ON v.id = ci.variant_id
         JOIN products p ON p.id = v.product_id
        WHERE ci.cart_id = $1
        ORDER BY ci.created_at ASC`,
      [cartId],
    );
    res.json({ id: cartId, items });
  } catch (err) {
    next(err);
  }
});

cartRouter.post("/items", requireAuth, async (req: Request, res: Response, next: NextFunction) => {
  try {
    const body = AddItemSchema.parse(req.body);
    const cartId = await findOrCreateOpenCart(req.user!.id);
    await withTransaction(async (client) => {
      const variant = await client.query<{ id: string; price_cents: number }>(
        `SELECT id, price_cents FROM product_variants WHERE sku = $1`,
        [body.sku],
      );
      if (variant.rows.length === 0) {
        throw new HttpError(404, "variant_not_found", `Unknown sku ${body.sku}`);
      }
      await client.query(
        `INSERT INTO cart_items (cart_id, variant_id, quantity, unit_price_cents)
         VALUES ($1, $2, $3, $4)
         ON CONFLICT (cart_id, variant_id)
         DO UPDATE SET quantity = cart_items.quantity + EXCLUDED.quantity`,
        [cartId, variant.rows[0].id, body.quantity, variant.rows[0].price_cents],
      );
    });
    res.status(201).json({ ok: true });
  } catch (err) {
    next(err);
  }
});

cartRouter.patch(
  "/items/:itemId",
  requireAuth,
  async (req: Request, res: Response, next: NextFunction) => {
    try {
      const body = PatchItemSchema.parse(req.body);
      if (body.quantity === 0) {
        await query(`DELETE FROM cart_items WHERE id = $1`, [req.params.itemId]);
        res.status(204).end();
        return;
      }
      await query(`UPDATE cart_items SET quantity = $2 WHERE id = $1`, [
        req.params.itemId,
        body.quantity,
      ]);
      res.json({ ok: true });
    } catch (err) {
      next(err);
    }
  },
);

cartRouter.delete(
  "/items/:itemId",
  requireAuth,
  async (req: Request, res: Response, next: NextFunction) => {
    try {
      await query(`DELETE FROM cart_items WHERE id = $1`, [req.params.itemId]);
      res.status(204).end();
    } catch (err) {
      next(err);
    }
  },
);
