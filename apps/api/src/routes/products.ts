import { Router, type Request, type Response, type NextFunction } from "express";
import { z } from "zod";
import { query } from "../db/pool.js";
import { HttpError } from "../middleware/error.js";

export const productsRouter = Router();

const ListQuerySchema = z.object({
  category: z.string().optional(),
  q: z.string().optional(),
  limit: z.coerce.number().int().min(1).max(100).default(24),
  cursor: z.string().optional(),
});

productsRouter.get("/", async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { category, q, limit } = ListQuerySchema.parse(req.query);
    const { rows } = await query(
      `SELECT p.id, p.slug, p.title, p.brand, p.category,
              MIN(v.price_cents) AS from_price_cents
         FROM products p
         JOIN product_variants v ON v.product_id = p.id
        WHERE p.active = true
          AND ($1::text IS NULL OR p.category = $1)
          AND ($2::text IS NULL OR p.title ILIKE '%' || $2 || '%')
        GROUP BY p.id
        ORDER BY p.created_at DESC
        LIMIT $3`,
      [category ?? null, q ?? null, limit],
    );
    res.json({ items: rows });
  } catch (err) {
    next(err);
  }
});

productsRouter.get("/:sku", async (req: Request, res: Response, next: NextFunction) => {
  try {
    const sku = req.params.sku;
    const { rows } = await query(
      `SELECT v.id AS variant_id, v.sku, v.price_cents, v.currency,
              p.id AS product_id, p.slug, p.title, p.description, p.brand
         FROM product_variants v
         JOIN products p ON p.id = v.product_id
        WHERE v.sku = $1 AND p.active = true`,
      [sku],
    );
    if (rows.length === 0) {
      throw new HttpError(404, "product_not_found", `No product with sku ${sku}`);
    }
    res.json(rows[0]);
  } catch (err) {
    next(err);
  }
});
