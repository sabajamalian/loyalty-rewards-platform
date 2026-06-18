import { apiClient } from "./client";

export interface CartLineDTO {
  id: string;
  variant_id: string;
  sku: string;
  title: string;
  quantity: number;
  unit_price_cents: number;
}

export interface CartDTO {
  id: string;
  items: CartLineDTO[];
}

export async function fetchCart(): Promise<CartDTO> {
  const { data } = await apiClient.get<CartDTO>("/cart");
  return data;
}

export async function addCartItem(sku: string, quantity = 1): Promise<void> {
  await apiClient.post("/cart/items", { sku, quantity });
}

export async function updateCartItem(itemId: string, quantity: number): Promise<void> {
  await apiClient.patch(`/cart/items/${itemId}`, { quantity });
}

export async function removeCartItem(itemId: string): Promise<void> {
  await apiClient.delete(`/cart/items/${itemId}`);
}
