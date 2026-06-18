import http from "node:http";
import express, { type Express } from "express";
import cors from "cors";
import helmet from "helmet";
import pinoHttp from "pino-http";
import pino from "pino";
import { config } from "./config.js";
import { errorHandler, notFoundHandler } from "./middleware/error.js";
import { usersRouter } from "./routes/users.js";
import { productsRouter } from "./routes/products.js";
import { cartRouter } from "./routes/cart.js";
import { checkoutRouter } from "./routes/checkout.js";
import { ordersRouter } from "./routes/orders.js";
import { pool } from "./db/pool.js";

export const logger = pino({
  level: config.LOG_LEVEL,
  base: { service: "loyalty-api", env: config.NODE_ENV },
});

export function createApp(): Express {
  const app = express();
  app.disable("x-powered-by");
  app.use(helmet());
  app.use(cors({ origin: true, credentials: true }));
  app.use(express.json({ limit: "256kb" }));
  app.use(pinoHttp({ logger }));

  app.get("/health", (_req, res) => {
    res.status(200).json({ status: "ok", version: process.env.APP_VERSION ?? "dev" });
  });

  app.use("/api/users", usersRouter);
  app.use("/api/products", productsRouter);
  app.use("/api/cart", cartRouter);
  app.use("/api/checkout", checkoutRouter);
  app.use("/api/orders", ordersRouter);

  app.use(notFoundHandler);
  app.use(errorHandler);
  return app;
}

async function main(): Promise<void> {
  const app = createApp();
  const server = http.createServer(app);

  server.listen(config.PORT, () => {
    logger.info({ port: config.PORT }, "api_listening");
  });

  const shutdown = async (signal: string): Promise<void> => {
    logger.info({ signal }, "shutdown_initiated");
    server.close(() => {
      logger.info("http_server_closed");
    });
    try {
      await pool.end();
      logger.info("pg_pool_closed");
    } catch (err) {
      logger.error({ err }, "pg_pool_close_error");
    }
    setTimeout(() => process.exit(0), 250).unref();
  };

  process.on("SIGINT", () => void shutdown("SIGINT"));
  process.on("SIGTERM", () => void shutdown("SIGTERM"));
  process.on("unhandledRejection", (reason) => {
    logger.error({ reason }, "unhandled_rejection");
  });
}

if (process.env.NODE_ENV !== "test") {
  void main();
}
