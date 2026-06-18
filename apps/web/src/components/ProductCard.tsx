import type { ProductSummary } from "../api/products";

export interface ProductCardProps {
  product: ProductSummary;
}

export function ProductCard({ product }: ProductCardProps): JSX.Element {
  return (
    <article className="product-card">
      <h3>{product.title}</h3>
      {product.brand && <p className="brand">{product.brand}</p>}
      <p className="price">From ${(product.from_price_cents / 100).toFixed(2)}</p>
    </article>
  );
}
