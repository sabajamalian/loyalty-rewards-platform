import { EventEmitter } from "node:events";

// Domain event bus.
//
// Currently in-process only; the platform team is evaluating moving to
// Azure Service Bus once the loyalty subscriber lands. Known event names:
//
//   user.created          { userId, email }
//   order.placed          { orderId, userId, total }
//   order.fulfilled       { orderId, fulfilledAt }
//
// TODO(loyalty): the loyalty service will subscribe to order.placed to
// accrue points and to user.created to provision a loyalty account on
// signup. Keep payloads stable: any new fields must be additive.
export type DomainEventName =
  | "user.created"
  | "order.placed"
  | "order.fulfilled";

export interface DomainEventPayloads {
  "user.created": { userId: string; email: string };
  "order.placed": { orderId: string; userId: string; total: number };
  "order.fulfilled": { orderId: string; fulfilledAt: string };
}

class TypedEventBus {
  private readonly emitter = new EventEmitter({ captureRejections: true });

  emit<E extends DomainEventName>(event: E, payload: DomainEventPayloads[E]): void {
    this.emitter.emit(event, payload);
  }

  on<E extends DomainEventName>(
    event: E,
    handler: (payload: DomainEventPayloads[E]) => void | Promise<void>,
  ): void {
    this.emitter.on(event, handler);
  }
}

export const events = new TypedEventBus();
