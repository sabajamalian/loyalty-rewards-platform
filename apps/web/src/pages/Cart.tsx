import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { fetchCart } from "../api/cart";
import { CartLine } from "../components/CartLine";

export function Cart(): JSX.Element {
  const { data, isLoading } = useQuery({ queryKey: ["cart"], queryFn: fetchCart });

  if (isLoading || !data) return <p>Loading cart...</p>;

  if (data.items.length === 0) {
    return (
      <section className="cart">
        <h1>Your cart is empty</h1>
        <Link to="/">Browse products</Link>
      </section>
    );
  }

  const subtotal = data.items.reduce(
    (acc, line) => acc + line.unit_price_cents * line.quantity,
    0,
  );

  return (
    <section className="cart">
      <h1>Your cart</h1>
      <ul>
        {data.items.map((line) => (
          <li key={line.id}>
            <CartLine line={line} />
          </li>
        ))}
      </ul>
      <p className="subtotal">Subtotal: ${(subtotal / 100).toFixed(2)}</p>
      <Link to="/checkout" className="cta">
        Checkout
      </Link>
    </section>
  );
}
