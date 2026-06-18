import { useParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { fetchProduct } from "../api/products";
import { addCartItem } from "../api/cart";

export function Product(): JSX.Element {
  const { sku = "" } = useParams();
  const { data, isLoading } = useQuery({
    queryKey: ["product", sku],
    queryFn: () => fetchProduct(sku),
    enabled: Boolean(sku),
  });

  const addToCart = useMutation({
    mutationFn: () => addCartItem(sku, 1),
  });

  if (isLoading || !data) return <p>Loading...</p>;

  return (
    <article className="product-detail">
      <h1>{data.title}</h1>
      {data.brand && <p className="brand">{data.brand}</p>}
      <p className="price">${(data.price_cents / 100).toFixed(2)}</p>
      <p>{data.description}</p>
      <button type="button" onClick={() => addToCart.mutate()}>
        {addToCart.isPending ? "Adding..." : "Add to cart"}
      </button>
    </article>
  );
}
