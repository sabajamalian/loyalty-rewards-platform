import { Header } from "./components/Header";
import { Footer } from "./components/Footer";
import { AppRoutes } from "./routes";

export default function App(): JSX.Element {
  return (
    <div className="app-shell">
      <Header />
      <main className="app-main">
        <AppRoutes />
      </main>
      <Footer />
    </div>
  );
}
