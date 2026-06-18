import { Link } from "react-router-dom";

export function Header(): JSX.Element {
  return (
    <header className="site-header">
      <Link to="/" className="logo">
        Storefront
      </Link>
      <nav>
        <Link to="/cart">Cart</Link>
        <Link to="/account">Account</Link>
      </nav>
    </header>
  );
}
