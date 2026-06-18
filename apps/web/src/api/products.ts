import { apiClient } from "./client";

export interface ProductSummary {
  id: string;
  slug: string;
  title: string;
  brand: string | null;
  category: string | null;
  from_price_cents: number;
}

export interface ProductDetail {
  product_id: string;
  variant_id: string;
  sku: string;
  slug: string;
  title: string;
  description: string | null;
  brand: string | null;
  price_cents: number;
  currency: string;
}

export async function listProducts(params?: {
  category?: string;
  q?: string;
}): Promise<ProductSummary[]> {
  const { data } = await apiClient.get<{ items: ProductSummary[] }>("/products", { params });
  return data.items;
}

export async function fetchProduct(sku: string): Promise<ProductDetail> {
  const { data } = await apiClient.get<ProductDetail>(`/products/${sku}`);
  return data;
}
