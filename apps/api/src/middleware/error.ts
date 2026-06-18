import type { Request, Response, NextFunction } from "express";
import { ZodError } from "zod";

export class HttpError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: unknown,
  ) {
    super(message);
    this.name = "HttpError";
  }
}

export function notFoundHandler(req: Request, res: Response): void {
  res.status(404).json({ error: "not_found", path: req.path });
}

export function errorHandler(
  err: unknown,
  req: Request,
  res: Response,
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  _next: NextFunction,
): void {
  const log = req.log ?? console;

  if (err instanceof ZodError) {
    log.warn({ issues: err.issues, path: req.path }, "validation_error");
    res.status(400).json({ error: "validation_error", issues: err.issues });
    return;
  }

  if (err instanceof HttpError) {
    log.warn({ code: err.code, status: err.status, path: req.path }, "http_error");
    res.status(err.status).json({ error: err.code, message: err.message, details: err.details });
    return;
  }

  log.error({ err, path: req.path }, "unhandled_error");
  res.status(500).json({ error: "internal_error" });
}
