import type { Request, Response, NextFunction } from "express";
import jwt from "jsonwebtoken";
import { config } from "../config.js";

export interface AuthenticatedUser {
  id: string;
  email: string;
  roles: string[];
}

declare global {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace Express {
    interface Request {
      user?: AuthenticatedUser;
    }
  }
}

export function requireAuth(req: Request, res: Response, next: NextFunction): void {
  const header = req.header("authorization");
  if (!header || !header.toLowerCase().startsWith("bearer ")) {
    res.status(401).json({ error: "missing_bearer_token" });
    return;
  }
  const token = header.slice(7).trim();
  try {
    const decoded = jwt.verify(token, config.JWT_SECRET, {
      issuer: config.JWT_ISSUER,
    }) as jwt.JwtPayload;

    if (!decoded.sub || typeof decoded.sub !== "string") {
      res.status(401).json({ error: "invalid_subject" });
      return;
    }

    req.user = {
      id: decoded.sub,
      email: (decoded.email as string) ?? "",
      roles: (decoded.roles as string[]) ?? [],
    };
    next();
  } catch (err) {
    res.status(401).json({ error: "invalid_token", detail: (err as Error).message });
  }
}

export function optionalAuth(req: Request, _res: Response, next: NextFunction): void {
  const header = req.header("authorization");
  if (!header) {
    next();
    return;
  }
  try {
    const token = header.replace(/^Bearer\s+/i, "");
    const decoded = jwt.verify(token, config.JWT_SECRET) as jwt.JwtPayload;
    if (decoded.sub && typeof decoded.sub === "string") {
      req.user = {
        id: decoded.sub,
        email: (decoded.email as string) ?? "",
        roles: (decoded.roles as string[]) ?? [],
      };
    }
  } catch {
    // best-effort; fall through unauthenticated
  }
  next();
}
