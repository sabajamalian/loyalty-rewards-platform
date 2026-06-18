import { withTransaction } from "../db/pool.js";
import type { PricedLine } from "./pricing.js";
import { HttpError } from "../middleware/error.js";

export async function reserveInventory(lines: ReadonlyArray<PricedLine>): Promise<void> {
  await withTransaction(async (client) => {
    for (const line of lines) {
      const { rows } = await client.query<{ on_hand: number; reserved: number }>(
        `SELECT on_hand, reserved FROM inventory WHERE variant_id = $1 FOR UPDATE`,
        [line.variant_id],
      );
      const inv = rows[0];
      if (!inv || inv.on_hand - inv.reserved < line.quantity) {
        throw new HttpError(409, "out_of_stock", `Insufficient stock for ${line.sku}`);
      }
      await client.query(
        `UPDATE inventory SET reserved = reserved + $2, updated_at = now()
          WHERE variant_id = $1`,
        [line.variant_id, line.quantity],
      );
    }
  });
}

export async function releaseInventory(lines: ReadonlyArray<PricedLine>): Promise<void> {
  await withTransaction(async (client) => {
    for (const line of lines) {
      await client.query(
        `UPDATE inventory
            SET reserved = GREATEST(reserved - $2, 0),
                updated_at = now()
          WHERE variant_id = $1`,
        [line.variant_id, line.quantity],
      );
    }
  });
}
