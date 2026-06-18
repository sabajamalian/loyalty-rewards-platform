import { Router, type Request, type Response, type NextFunction } from "express";
import { z } from "zod";
import { requireAuth } from "../middleware/auth.js";
import { query } from "../db/pool.js";
import { HttpError } from "../middleware/error.js";

export const usersRouter = Router();

const PatchMeSchema = z.object({
  display_name: z.string().min(1).max(120).optional(),
  phone: z.string().min(5).max(32).optional(),
});

usersRouter.get("/me", requireAuth, async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { rows } = await query<{
      id: string;
      email: string;
      display_name: string;
      phone: string | null;
      created_at: Date;
    }>(
      `SELECT id, email, display_name, phone, created_at
       FROM users
       WHERE id = $1 AND deleted_at IS NULL`,
      [req.user!.id],
    );
    if (rows.length === 0) {
      throw new HttpError(404, "user_not_found", "User not found");
    }
    res.json(rows[0]);
  } catch (err) {
    next(err);
  }
});

usersRouter.patch("/me", requireAuth, async (req: Request, res: Response, next: NextFunction) => {
  try {
    const body = PatchMeSchema.parse(req.body);
    const { rows } = await query(
      `UPDATE users
         SET display_name = COALESCE($2, display_name),
             phone        = COALESCE($3, phone),
             updated_at   = now()
       WHERE id = $1 AND deleted_at IS NULL
       RETURNING id, email, display_name, phone`,
      [req.user!.id, body.display_name ?? null, body.phone ?? null],
    );
    res.json(rows[0]);
  } catch (err) {
    next(err);
  }
});
