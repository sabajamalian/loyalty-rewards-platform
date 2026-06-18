import { useQuery } from "@tanstack/react-query";
import { fetchMe } from "../api/users";

export function Account(): JSX.Element {
  const { data, isLoading } = useQuery({ queryKey: ["me"], queryFn: fetchMe });

  if (isLoading || !data) return <p>Loading account...</p>;

  return (
    <section className="account">
      <h1>Account</h1>
      <dl>
        <dt>Name</dt>
        <dd>{data.display_name}</dd>
        <dt>Email</dt>
        <dd>{data.email}</dd>
        <dt>Phone</dt>
        <dd>{data.phone ?? "-"}</dd>
      </dl>
      {/* TODO(loyalty): render points balance, tier, and recent ledger
          entries here. The summary card should link to /account/rewards. */}
    </section>
  );
}
