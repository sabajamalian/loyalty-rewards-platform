export interface Product {
  id: string;
  slug: string;
  title: string;
  description: string | null;
  brand: string | null;
  category: string | null;
  active: boolean;
}

export interface ProductVariant {
  id: string;
  product_id: string;
  sku: string;
  option_name: string;
  option_value: string;
  price_cents: number;
  currency: string;
  weight_grams: number | null;
}

export interface InventoryRecord {
  variant_id: string;
  on_hand: number;
  reserved: number;
  reorder_at: number;
}
