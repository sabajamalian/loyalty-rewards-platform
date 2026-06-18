import { config } from "../config.js";
import { HttpError } from "../middleware/error.js";

export interface AuthorizeArgs {
  orderId: string;
  amountCents: number;
  currency: string;
  paymentMethodId: string;
}

export interface AuthorizationResult {
  providerRef: string;
  status: "authorized";
  amountCents: number;
  currency: string;
  orderId: string;
}

// Thin wrapper over the Stripe SDK. Kept as a stub here so unit tests can
// import the module without an active Stripe key. The production build
// substitutes this with src/services/payments.stripe.ts via the build
// script in apps/api/scripts/build.ts.
export async function authorizePayment(args: AuthorizeArgs): Promise<AuthorizationResult> {
  if (!config.STRIPE_SECRET_KEY) {
    // In development the gateway is short-circuited.
    return {
      providerRef: `dev_${args.orderId}`,
      status: "authorized",
      amountCents: args.amountCents,
      currency: args.currency,
      orderId: args.orderId,
    };
  }
  // Real implementation: stripe.paymentIntents.create({...}).
  throw new HttpError(501, "not_implemented", "Stripe authorization stub");
}

export async function capturePayment(auth: AuthorizationResult): Promise<void> {
  if (auth.providerRef.startsWith("dev_")) return;
  // Real implementation: stripe.paymentIntents.capture(auth.providerRef).
  throw new HttpError(501, "not_implemented", "Stripe capture stub");
}
