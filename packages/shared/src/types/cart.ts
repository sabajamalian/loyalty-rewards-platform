export type CartStatus = "open" | "converted" | "abandoned";

export interface Cart {
  id: string;
  user_id: string | null;
  status: CartStatus;
  currency: string;
  created_at: string;
  updated_at: string;
}

export interface CartItem {
  id: string;
  cart_id: string;
  variant_id: string;
  quantity: number;
  unit_price_cents: number;
}
