import { Router, type Request, type Response, type NextFunction } from "express";
import { requireAuth } from "../middleware/auth.js";
import { query } from "../db/pool.js";
import { HttpError } from "../middleware/error.js";

export const ordersRouter = Router();

ordersRouter.get("/", requireAuth, async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { rows } = await query(
      `SELECT id, status, total_cents, currency, placed_at
         FROM orders
        WHERE user_id = $1
        ORDER BY placed_at DESC
        LIMIT 50`,
      [req.user!.id],
    );
    res.json({ items: rows });
  } catch (err) {
    next(err);
  }
});

ordersRouter.get("/:id", requireAuth, async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { rows } = await query(
      `SELECT o.*, COALESCE(json_agg(oi.*) FILTER (WHERE oi.id IS NOT NULL), '[]') AS items
         FROM orders o
         LEFT JOIN order_items oi ON oi.order_id = o.id
        WHERE o.id = $1 AND o.user_id = $2
        GROUP BY o.id`,
      [req.params.id, req.user!.id],
    );
    if (rows.length === 0) {
      throw new HttpError(404, "order_not_found", "Order not found");
    }
    res.json(rows[0]);
  } catch (err) {
    next(err);
  }
});
