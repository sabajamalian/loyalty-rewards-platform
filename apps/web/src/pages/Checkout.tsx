import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchCart } from "../api/cart";

export function Checkout(): JSX.Element {
  const { data: cart } = useQuery({ queryKey: ["cart"], queryFn: fetchCart });
  const [shippingAddressId] = useState<string>("");

  // TODO(loyalty): the loyalty redemption widget renders here, between the
  // order summary and the payment section. It should call the upcoming
  // POST /api/checkout/quote with `redeem_points` and re-render totals
  // when the user changes the redemption amount.
  return (
    <section className="checkout">
      <h1>Checkout</h1>
      <div className="checkout-grid">
        <section>
          <h2>Order summary</h2>
          <ul>
            {cart?.items.map((line) => (
              <li key={line.id}>
                {line.title} x {line.quantity}
              </li>
            ))}
          </ul>
        </section>

        {/* Loyalty widget mount point. Keep this slot stable; the spec calls
            it out as the integration anchor for the rewards feature. */}
        <section className="loyalty-slot" aria-label="Rewards redemption">
          {/* Intentionally empty in v1.4; populated when loyalty ships. */}
        </section>

        <section>
          <h2>Payment</h2>
          <button type="button" disabled={!shippingAddressId}>
            Place order
          </button>
        </section>
      </div>
    </section>
  );
}
