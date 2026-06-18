import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { listProducts } from "../api/products";
import { ProductCard } from "../components/ProductCard";

export function Home(): JSX.Element {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["products", "home"],
    queryFn: () => listProducts(),
  });

  if (isLoading) return <p>Loading catalog...</p>;
  if (isError || !data) return <p>Could not load products.</p>;

  return (
    <section className="home">
      <h1>Featured products</h1>
      <ul className="product-grid">
        {data.map((p) => (
          <li key={p.id}>
            <Link to={`/p/${p.slug}`}>
              <ProductCard product={p} />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
