import { useMutation, useQueryClient } from "@tanstack/react-query";
import { removeCartItem, updateCartItem, type CartLineDTO } from "../api/cart";

export interface CartLineProps {
  line: CartLineDTO;
}

export function CartLine({ line }: CartLineProps): JSX.Element {
  const qc = useQueryClient();

  const update = useMutation({
    mutationFn: (qty: number) => updateCartItem(line.id, qty),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["cart"] }),
  });

  const remove = useMutation({
    mutationFn: () => removeCartItem(line.id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["cart"] }),
  });

  return (
    <div className="cart-line">
      <span className="title">{line.title}</span>
      <input
        type="number"
        min={1}
        max={99}
        value={line.quantity}
        onChange={(e) => update.mutate(Number(e.target.value))}
      />
      <span className="line-total">
        ${((line.unit_price_cents * line.quantity) / 100).toFixed(2)}
      </span>
      <button type="button" onClick={() => remove.mutate()}>
        Remove
      </button>
    </div>
  );
}
