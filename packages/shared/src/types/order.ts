export type OrderStatus = "pending" | "paid" | "fulfilled" | "cancelled" | "refunded";

export interface Order {
  id: string;
  user_id: string;
  cart_id: string | null;
  status: OrderStatus;
  subtotal_cents: number;
  tax_cents: number;
  shipping_cents: number;
  discount_cents: number;
  total_cents: number;
  currency: string;
  shipping_address_id: string | null;
  billing_address_id: string | null;
  placed_at: string;
  fulfilled_at: string | null;
}

export interface OrderItem {
  id: string;
  order_id: string;
  variant_id: string;
  sku_snapshot: string;
  title_snapshot: string;
  quantity: number;
  unit_price_cents: number;
  line_total_cents: number;
}

export type PaymentStatus = "authorized" | "captured" | "failed" | "refunded";

export interface Payment {
  id: string;
  order_id: string;
  provider: string;
  provider_ref: string;
  status: PaymentStatus;
  amount_cents: number;
  currency: string;
  created_at: string;
}
