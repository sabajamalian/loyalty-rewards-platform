# Loyalty and Rewards - Kickoff Brainstorm
- Date: 2026-06-10
- Time: 10:00 to 11:30 PT
- Location: Hybrid (Seattle HQ + Zoom)
- Facilitator: Priya Raman
- Note-taker: (auto-transcribed; lightly edited)
- Attendees: Priya Raman (PM), Marcus Weller (Eng Lead), Hana Sato (BE), Diego Alvarez (FE), Lin Zhao (Data), Tomas Becker (Security), Aisha Bello (Customer Success), Robert Kim (Finance)

## Agenda
1. Business goals and competitor benchmarks
2. Tier model and qualification rules
3. Earn and burn mechanics
4. Pricing pipeline and checkout integration
5. Data, analytics, and fraud signals
6. Security, privacy, and compliance
7. Rollout plan and dependencies
8. Open questions, decisions, and action items

## Transcript

**[10:00:12] Priya Raman (PM):** Good morning everyone, and thanks for making space on a Wednesday. Let me frame this quickly. Our top-line goal for the Loyalty and Rewards program is a fifteen percent lift in repeat purchase rate within two quarters of launch. Secondary goal is raising average order value. Tertiary, but important, is giving Customer Success a softer answer than store credit when things go wrong. I want us to leave this room with a shared shape of v1, not a finished spec.

**[10:00:58] Priya Raman (PM):** I have eight agenda items. We will probably only get through six. The two competitor benchmarks I keep coming back to are Sephora Beauty Insider, which is tier-driven, and Starbucks Rewards, which is points-driven. We will likely land somewhere hybrid. Robert, you wanted to lead with the financial framing?

**[10:01:34] Robert Kim (Finance):** Yes, briefly. Every million points outstanding is roughly ten thousand dollars of liability on our balance sheet, assuming a one cent redemption value. That is the number to keep in your head. If we issue points freely and never expire them, we are accruing a real liability that audit will ask about at year end. So expiration policy and redemption caps are not nice-to-haves for me, they are required for sign-off.

**[10:02:21] Priya Raman (PM):** Noted, and that ties directly to our expiration discussion later. Marcus, scope reality check, what is your gut on a v1 launch by Q4?

**[10:02:39] Marcus Weller (Eng Lead):** My gut is that Q4 is achievable only if v1 is genuinely thin. Points earn, points burn, three tiers, account page surface, checkout widget. Anything beyond that, including referral bonuses, review bonuses, fraud heuristics beyond a simple cap, and SMS notifications, I would push to v1.1 or later. I will keep saying "phase it" until you all are tired of hearing me.

**[10:03:25] Priya Raman (PM):** Fair. Let us start with the tier model. My current strawman is Silver, Gold, Platinum, qualified on trailing twelve month spend. Silver from zero, Gold at five hundred dollars, Platinum at fifteen hundred dollars. Aisha, does that match what customers seem to expect from support conversations?

**[10:04:02] Aisha Bello (Customer Success):** Mostly yes. The pattern in our tickets is that customers compare us to programs they already know. They say things like "I am gold at Sephora, why am I nothing here." Three tiers feels right. The friction we see in tickets is when the qualification rules are opaque. So whatever we land on, the rules need to be visible on the account page in plain English.

**[10:04:48] Priya Raman (PM):** Good. We need the system to display each customer's current tier, their trailing twelve month qualifying spend, and the dollar amount remaining to the next tier on the account page. Let us write that down as a functional requirement.

**[10:05:11] Hana Sato (BE):** Quick clarification before we go further. Trailing twelve months from when, exactly? From the order's paid timestamp? From shipped? From delivered? Returns and chargebacks complicate this. If someone qualifies for Platinum on a Friday and returns half their order on Monday, do they instantly drop, or is there a grace period?

**[10:05:48] Priya Raman (PM):** That is a great question. My instinct is paid timestamp for qualification, with a grace period of thirty days at the higher tier after a return drops you below. Marcus, feasibility?

**[10:06:14] Marcus Weller (Eng Lead):** Doable, but it adds state. We are not just storing tier, we are storing tier with an expiry timestamp for the grace window. Hana, that is going to land on you.

**[10:06:32] Hana Sato (BE):** Understood. I will model it as current_tier plus tier_floor_until, where tier_floor_until is non-null during a grace window. That keeps reads cheap. Writes happen on three events: order paid, order refunded, anniversary recompute.

**[10:07:05] Diego Alvarez (FE):** From a UX standpoint, please give me a clear API for "current effective tier" so I do not have to do that math on the client. The progress bar on the account page should not be reasoning about grace periods.

**[10:07:24] Hana Sato (BE):** Agreed, the read API will return effective tier plus a structured "explanation" object with qualifying spend, threshold, and any active grace window. Client should never compute tier.

**[10:07:51] Tomas Becker (Security):** While we are on the data model, I want to flag something I will keep flagging. The loyalty_account record is going to accumulate behavioral data: spend totals, point balances, redemption patterns. Under GDPR, that is personal data tied to an identifiable user. We need to design this so that an Article 17 erasure request can be honored without breaking the points ledger for accounting.

**[10:08:36] Tomas Becker (Security):** My recommendation is a hard split: a points_ledger that stores immutable, append-only entries keyed by an internal account id, and a loyalty_account_pii table that stores anything user-identifiable. Erasure nukes the PII row, ledger entries are anonymized but preserved.

**[10:09:11] Hana Sato (BE):** I like that. It also helps with our financial audit story, since the ledger is the source of truth for liability and is immutable. We need an audit trail on the points ledger that survives PII erasure, and we need to retain ledger entries for the period required by finance, which I think is seven years.

**[10:09:38] Robert Kim (Finance):** Seven years is correct for US tax purposes. Let us not go shorter than that.

**[10:09:50] Priya Raman (PM):** Let us mark that as a non-functional requirement: points ledger entries must be retained for at least seven years, and erasure of PII must not break ledger integrity. Tomas, will you draft the data classification matrix for this?

**[10:10:14] Tomas Becker (Security):** ACTION: Tomas to draft a data classification matrix for loyalty_account, points_ledger, and tier_history by next Friday.

**[10:10:32] Priya Raman (PM):** Perfect. Back to tiers. Marcus, the proposal also includes free returns at Platinum. You had a face when I said that.

**[10:10:48] Marcus Weller (Eng Lead):** Yes, my finance face. Free returns at Platinum sounds great in a pitch deck. The reality is that returns at our average order value run about eight to twelve dollars in shipping plus restocking. If five percent of customers reach Platinum, and they return at the rate Aisha tells me they do, we are subsidizing materially. I would rather offer free standard shipping at Platinum and keep returns at the regular policy.

**[10:11:32] Aisha Bello (Customer Success):** Free shipping is what customers ask for in tickets, by the way. "Free returns" rarely comes up unsolicited. Free shipping is the recurring ask.

**[10:11:50] Priya Raman (PM):** Robert?

**[10:11:54] Robert Kim (Finance):** Free standard shipping at Platinum is more defensible. I would still want a cap, like "free shipping on orders over thirty five dollars" so we are not eating shipping on a five dollar lipstick.

**[10:12:18] Priya Raman (PM):** Disagreement noted between "free shipping unconditional at Platinum" and "free shipping with a minimum threshold." Let us mark that as an open question and bring numbers to the next session. Lin, can your team model the cost differential?

**[10:12:42] Lin Zhao (Data):** ACTION: Lin to model shipping subsidy cost at Platinum tier under both unconditional and threshold-gated policies, by next Wednesday. I will need order data and current shipping cost per order from the fulfillment team.

**[10:13:08] Priya Raman (PM):** Good. Earn rules. My strawman: one point per dollar spent on qualifying purchases. Bonus categories at two times. Promo multipliers for events like Black Friday, three to five times. A sign up bonus of two hundred points, a referral bonus of five hundred points to both parties on a qualifying first order, and a fifty point bonus for writing a verified review. Reactions?

**[10:13:48] Lin Zhao (Data):** Hard pushback on review bonuses. We have seen this fail at three other companies I have worked at. The moment you tie points to reviews, you incentivize low effort five star reviews and you pollute your review corpus. The fraud signal is also obvious in retrospect, but the reputational cleanup is painful. I would not ship this in v1, and arguably not at all.

**[10:14:22] Priya Raman (PM):** Strong reaction, fair. Tomas, do you agree?

**[10:14:30] Tomas Becker (Security):** I agree, and I would add that some jurisdictions, including the EU under the omnibus directive, require disclosure that reviews are incentivized. That adds compliance overhead. I would rather avoid the category entirely.

**[10:14:55] Priya Raman (PM):** Decision: review-writing bonuses are out of scope for v1. We will reconsider only with a fraud detection plan in place. Let us also explicitly mark referral bonuses as in scope but with a velocity cap to prevent farming.

**[10:15:24] Tomas Becker (Security):** Speaking of referral farming, the abuse vectors I worry about are referral chains where one user refers many fake accounts, and account stuffing where someone creates multiple accounts to claim sign up bonuses. We need rate limits on the redemption endpoint and per-account daily redemption caps. We also need device fingerprint and IP velocity checks at signup.

**[10:16:02] Marcus Weller (Eng Lead):** Per-account daily redemption cap is cheap to implement and I would put that in v1. Device fingerprinting is its own project; we do not have that infrastructure today. I would scope v1 to the per-account cap and basic IP rate limiting on the redemption endpoint.

**[10:16:28] Tomas Becker (Security):** Agreed, with a caveat. We need the system to support a configurable per-account daily redemption cap, defaulting to fifty thousand points, and the redemption endpoint must enforce rate limits at no more than ten requests per minute per account.

**[10:16:55] Priya Raman (PM):** Both captured as functional requirements. Hana, on earn rules, where does the points calculation happen?

**[10:17:08] Hana Sato (BE):** It needs to happen in a single place, downstream of the order service, listening to an order_paid event. The reason I am insisting on a single place is idempotency. If the order service retries the event, we cannot double-credit. Each ledger entry must be keyed by a deterministic id, like order_id plus event_type, and writes must be idempotent on that key.

**[10:17:48] Hana Sato (BE):** Related concern: event ordering. If a refund event arrives before the original paid event, due to network reordering or replay, we must not produce a negative balance from a phantom claw back. The ledger needs to handle out-of-order arrival gracefully, probably by buffering refunds whose corresponding paid entry is not yet present, with a timeout and a dead-letter queue.

**[10:18:30] Marcus Weller (Eng Lead):** That is real complexity. Are we sure event ordering is not guaranteed?

**[10:18:42] Hana Sato (BE):** It is not guaranteed. The order service uses Kafka with multiple partitions and the partition key is order_id, so within a single order ordering is preserved, but the consumer can still process out of order if we parallelize across orders. For loyalty, since each refund references a specific order_id, partition-by-order gives us per-order ordering guarantees. So in practice we are fine, but I want it documented.

**[10:19:18] Priya Raman (PM):** Document it as an assumption: per-order event ordering is preserved by Kafka partitioning on order_id. If that ever changes, loyalty needs to revisit. Let us write that as a non-functional dependency.

**[10:19:42] Priya Raman (PM):** Burn mechanics. The strawman is: minimum redemption threshold of five hundred points, redemption applied at checkout as a line-item discount, one cent per point. Diego, talk to me about the checkout UX.

**[10:20:08] Diego Alvarez (FE):** Five hundred or one thousand minimum is a real debate. Five hundred lets people redeem sooner, which drives engagement. One thousand reduces operational noise and keeps redemptions meaningful. I would rather start at five hundred and tighten if abuse appears, but I do not feel strongly.

**[10:20:35] Robert Kim (Finance):** I prefer one thousand. Smaller redemptions create more ledger entries, more support tickets, and the perceived value of a five dollar discount is low.

**[10:20:52] Aisha Bello (Customer Success):** From the support side, lower threshold is better. The number one ticket category for any loyalty program is "I have points, why can I not use them." Five hundred points means people can redeem on their second or third order, which builds habit.

**[10:21:18] Priya Raman (PM):** Real disagreement between Robert and Aisha. Let us mark that as an open question. We will run the numbers on expected redemption frequency at five hundred versus one thousand and decide before spec lock. Lin?

**[10:21:42] Lin Zhao (Data):** ACTION: Lin to model expected redemption volume and average ticket impact at five hundred versus one thousand point thresholds, by next Friday.

**[10:22:05] Diego Alvarez (FE):** On the redemption widget itself, I want to flag two UX issues. One, partial redemption. If a customer has twelve hundred points, can they redeem just five hundred and keep the rest? My instinct is yes, with a slider or a few preset chips. Two, the widget needs to play nicely with promo codes already in cart.

**[10:22:42] Hana Sato (BE):** That is the pricing pipeline question. Today the order is: subtotal, then promo codes, then tax, then shipping. We need to decide where loyalty discount fits. My proposal is: subtotal, then promo codes, then loyalty redemption, then tax, then shipping. That way loyalty is applied on the post-promo total but is tax-deductible like any discount.

**[10:23:18] Robert Kim (Finance):** I would want to confirm with the tax team that loyalty redemption is treated as a price reduction and not as tender. That changes whether sales tax applies to the pre-redemption or post-redemption amount, and the answer varies by jurisdiction.

**[10:23:48] Tomas Becker (Security):** Add to that, in some EU jurisdictions, loyalty points redeemed for goods can be treated as consideration for VAT purposes. So the answer for US may differ from EU.

**[10:24:10] Priya Raman (PM):** Open question: loyalty redemption ordering in the pricing pipeline, including tax treatment. ACTION: Robert to consult with tax team on US treatment, and Tomas to scope EU implications, both by end of next week.

**[10:24:38] Diego Alvarez (FE):** Stacking with promo codes. Yes or no?

**[10:24:48] Priya Raman (PM):** My preference is yes, stack, because the conversion data from promo-code email campaigns is too good to break. Marcus?

**[10:25:02] Marcus Weller (Eng Lead):** Stacking is fine if pricing pipeline handles it predictably. We need the system to apply loyalty redemption after percentage-based promo codes, so that customers do not lose points value when a promo code already discounted the cart heavily. Hana, that is the order you proposed, right?

**[10:25:30] Hana Sato (BE):** Right. Promos first, then loyalty as a fixed line-item discount.

**[10:25:42] Diego Alvarez (FE):** Edge case: cart subtotal after promos is less than the redemption amount. Customer has twelve hundred points and wants to redeem one thousand, but the cart is only worth eight dollars after promos. Do we cap at cart total, or reject?

**[10:26:10] Hana Sato (BE):** Cap at cart total minus shipping, and only redeem the points actually used. So if they tried to redeem one thousand but only eight dollars worth applied, we deduct eight hundred points, not one thousand. That avoids customers losing points to rounding.

**[10:26:42] Diego Alvarez (FE):** Got it. UX needs to communicate that clearly. The widget will show "redeeming eight hundred points for eight dollars off" even if the customer asked for one thousand.

**[10:27:08] Priya Raman (PM):** Captured. We need the system to never deduct more points than were actually applied as discount. Let us also be explicit: gift cards do not earn points, and points cannot be redeemed on gift card purchases. That is the standard industry rule and it closes a money-laundering vector.

**[10:27:38] Tomas Becker (Security):** Strongly agree. Gift card laundering through loyalty points is a known abuse pattern. That is a hard rule.

**[10:27:54] Aisha Bello (Customer Success):** Subscription orders. We have a small but growing subscribe-and-save segment. Do they earn points on each delivery, or only on the initial signup?

**[10:28:14] Priya Raman (PM):** Per delivery, based on the actual amount charged. That keeps the program neutral to subscription versus one-time. Hana, that means the subscription billing service needs to emit order_paid events the same way as one-time orders.

**[10:28:42] Hana Sato (BE):** It already does, as of the Q1 unification project. We are fine on that. I will add a confirmation test to my list.

**[10:28:58] Aisha Bello (Customer Success):** Partial refunds. If a customer buys three items for a hundred dollars, earns one hundred points, and returns one item for thirty dollars, do we claw back thirty points?

**[10:29:22] Hana Sato (BE):** Yes. Claw back is proportional to the refunded amount. We need the system to issue a negative ledger entry equal to the points originally earned for the refunded portion. Bonus multipliers should also claw back proportionally.

**[10:29:52] Robert Kim (Finance):** What if the claw back would make the balance negative? Customer earned points, redeemed them, then returned the original order.

**[10:30:14] Hana Sato (BE):** The ledger goes negative. Period. We do not silently zero it. The account is in a deficit and any new earn first restores the balance before becoming spendable. That protects us from the obvious abuse: earn, redeem, refund, walk away with a free discount.

**[10:30:42] Tomas Becker (Security):** I want this written explicitly: customer-facing UI should display "available balance" which is max(zero, ledger_balance), but the ledger itself can go negative. Audit log must capture every negative-balance transition for fraud review.

**[10:31:08] Priya Raman (PM):** Captured as a non-functional requirement: every transition into negative balance generates an audit log entry with retention of at least seven years.

**[10:31:30] Priya Raman (PM):** Expiration. The strawman is: points expire after twenty four months of account inactivity, with warning emails at ninety, thirty, and seven days before expiration. Robert, your ask?

**[10:31:54] Robert Kim (Finance):** Twenty four months of inactivity is reasonable. Some programs use rolling expiration on each point batch, which is more aggressive but operationally noisy. Account-inactivity expiration is a good compromise. The liability accrual stops compounding indefinitely.

**[10:32:24] Aisha Bello (Customer Success):** I want to push back gently. Expiration generates a tail of support tickets, all of them angry. Even with three warning emails, customers do not read them. Could we expire to a frozen state instead of nuking the points? So if they come back at month twenty seven, we can manually restore on a CS request.

**[10:33:00] Priya Raman (PM):** That is a kind compromise. Hana, feasibility?

**[10:33:08] Hana Sato (BE):** Easy. Expired points become a ledger entry of type "expired" with the original amount, and CS tooling can issue a counter-entry of type "cs_restore" to bring them back. We just need a policy for how far back CS can restore. Twelve months past expiration?

**[10:33:38] Aisha Bello (Customer Success):** Twelve months past expiration is generous and matches what I would want for goodwill cases.

**[10:33:54] Priya Raman (PM):** Decision: points expire after twenty four months of account inactivity, with warning emails at ninety, thirty, and seven days. Expired points are recoverable by CS for up to twelve months past expiration via an audited restore action.

**[10:34:24] Aisha Bello (Customer Success):** Which brings me to the CS tooling. We need an internal tool, probably integrated into our existing Zendesk admin, where a CS rep can: view a customer's current balance, see the full ledger history, issue a manual adjustment with a required reason code, and trigger a restore for expired points. Every action must be logged with the rep's identity and a timestamp.

**[10:35:02] Tomas Becker (Security):** ACTION: Tomas to define the audit log schema and access controls for CS adjustments, by end of June.

**[10:35:18] Marcus Weller (Eng Lead):** That CS tool is a mini-product unto itself. I want to scope it carefully. v1 is read-only ledger view plus a single "adjust balance" action with a reason code dropdown. Restore from expired and bulk adjustments can come in v1.1.

**[10:35:48] Aisha Bello (Customer Success):** I can live with that as long as the read-only view exists from day one. Right now we have nothing, and that is the worst.

**[10:36:08] Priya Raman (PM):** Captured. v1 CS tool: read-only ledger view, single adjust action with reason code, full audit log. v1.1 adds restore and bulk operations.

**[10:36:32] Priya Raman (PM):** Account integration. We have an existing user table with JWT auth. The proposal is a new loyalty_account table with a one-to-one relationship to user. Hana?

**[10:36:52] Hana Sato (BE):** Yes, one-to-one keyed on user_id. The loyalty_account row is created lazily on first qualifying event, not at user signup, to avoid bloating the table with inactive users. We need the system to auto-provision a loyalty_account on first earn event.

**[10:37:24] Hana Sato (BE):** Open question: do we backfill historic spend for existing users? If a customer has been with us for three years and spent ten thousand dollars, do they get tier credit for that? It would be a great launch moment but it is a substantial migration.

**[10:37:52] Marcus Weller (Eng Lead):** I would defer that decision. It is independent of the core build. We can ship v1 to existing users as if they all start at Silver, and run a backfill job as a separate work item if marketing wants it.

**[10:38:18] Priya Raman (PM):** Agreed, defer. Open question: backfill historic spend at launch. Decision needed before launch but not before spec lock.

**[10:38:36] Diego Alvarez (FE):** UX surfaces. To recap what I have: account page shows balance, current tier, progress bar to next tier, recent ledger entries. Checkout shows redemption widget. Email receipts show points earned on the order. Did I miss anything?

**[10:39:02] Priya Raman (PM):** Cart page placement. I had it in the original draft and pulled it. Should the cart page show "you will earn X points" before checkout?

**[10:39:18] Diego Alvarez (FE):** I would argue yes, on cart and on the product detail page for higher-priced items. The Sephora insight is that visible points motivate add-to-cart. But it adds complexity because the points calculation has to run on partial cart state.

**[10:39:48] Hana Sato (BE):** Calculating "points you will earn" before order creation requires a stateless points-quote endpoint. Doable. We need the system to expose a points-quote API that takes a cart payload and returns points-to-be-earned, without persisting anything.

**[10:40:16] Diego Alvarez (FE):** Disagreement: I want the points quote on cart and PDP. Marcus, you are about to say "phase it."

**[10:40:30] Marcus Weller (Eng Lead):** Phase it. The points-quote endpoint is fine, but the PDP integration has frontend and SEO implications I do not want to scope into v1. Cart page in v1, PDP in v1.1.

**[10:40:54] Priya Raman (PM):** Open question parked: PDP points display. v1 will have it on cart and account page only. Diego, are you okay with that?

**[10:41:14] Diego Alvarez (FE):** Begrudgingly yes.

**[10:41:22] Diego Alvarez (FE):** Accessibility. The redemption widget on checkout needs to be WCAG 2.1 AA compliant. That means full keyboard operation, proper ARIA labels on the slider or chip group, clear focus states, and a screen reader narrative that announces "redeemed eight hundred points for eight dollars off, new total twelve dollars." That is a non-trivial design problem and I want a real review pass with our accessibility consultant.

**[10:41:58] Priya Raman (PM):** Captured as a non-functional requirement: all loyalty UI surfaces must meet WCAG 2.1 AA. ACTION: Diego to schedule an a11y review with the consultant before code freeze, by mid-July.

**[10:42:24] Diego Alvarez (FE):** Mobile constraints. Our checkout on mobile is already cramped. The redemption widget needs to collapse into a single line "Use points" call to action that expands into the full control. I will have a design ready next week.

**[10:42:48] Diego Alvarez (FE):** ACTION: Diego to have redemption widget designs in Figma for both desktop and mobile by next Friday.

**[10:43:08] Priya Raman (PM):** Lin, your turn. Analytics.

**[10:43:18] Lin Zhao (Data):** We need three core events: points_earned, points_redeemed, tier_changed. Each carries the user_id, ledger_entry_id, amount, balance_after, source (order_id or other), and timestamp. We need them to land in our existing event pipeline so they can be joined to order events using order_id, and to user events using user_id. That is the bare minimum to measure repeat-purchase lift.

**[10:44:00] Lin Zhao (Data):** I also want a points_quote_viewed event from the cart and account pages, so we can correlate visibility with conversion. That is for product analytics, not for the financial ledger.

**[10:44:24] Lin Zhao (Data):** A bigger gap: we do not have a real A/B testing framework. We have a feature flag library that supports percentage rollouts, but no proper experimentation platform with variant assignment and statistical readout. To measure the fifteen percent repeat-purchase lift, we need either a proper experiment or a holdout group. I would like to propose a holdout group of five percent of users who never see the program, persisted for at least two quarters.

**[10:45:08] Marcus Weller (Eng Lead):** Holdout is feasible. The feature flag system can do user-stable bucketing. The harder part is making sure the holdout group does not get UI elements, points, or emails, while still being measurable.

**[10:45:34] Priya Raman (PM):** Captured. We need the system to support a five percent holdout group, identified by user-stable bucketing, that sees no loyalty UI and accrues no points. ACTION: Lin to draft the measurement plan and holdout design by end of June.

**[10:46:02] Tomas Becker (Security):** Two privacy concerns about analytics. One, the points_earned and points_redeemed events should not include PII fields, only ids. Two, if we send these events to any third-party processor like Segment or Snowplow, we need to confirm our DPA covers loyalty data, since it is a new category of personal data.

**[10:46:36] Lin Zhao (Data):** Our pipeline is internal up to the warehouse, then goes out to a third-party BI tool. I will check the DPA. ACTION: Lin to confirm DPA coverage for loyalty event data, by end of next week.

**[10:47:04] Tomas Becker (Security):** Good. Continuing on privacy. GDPR Article 17, the right to erasure. When a user invokes erasure, we must delete or anonymize their PII within thirty days. As I said earlier, the ledger stays, but the personal identifiers go. We need the system to support a documented erasure workflow that preserves financial integrity.

**[10:47:42] Tomas Becker (Security):** Article 20, data portability. Users can request an export of their loyalty data. We need an export endpoint, even if it is a manual CS-driven process in v1.

**[10:48:08] Priya Raman (PM):** Captured. v1 may have a manual export, but the data model must support generating it. v1.1 can automate.

**[10:48:24] Tomas Becker (Security):** PCI scope. The loyalty system itself does not touch card data, so it is not in PCI scope, but we need to make sure that nothing in the points ledger or the CS tool includes the last four of the card or any payment token. I have seen this leak through "order summary" components that get reused. Code review should explicitly check this.

**[10:49:00] Priya Raman (PM):** Tomas, please add that to your security review checklist for the project.

**[10:49:14] Tomas Becker (Security):** Will do.

**[10:49:22] Priya Raman (PM):** Notifications. Transactional emails through SendGrid, in-app banners on the account page. Aisha, you wanted to raise SMS?

**[10:49:38] Aisha Bello (Customer Success):** Yes, but I want to park it. SMS is a frequent ask in tickets but it is a separate compliance project, especially with TCPA in the US. I want it on the roadmap, not in v1.

**[10:50:00] Priya Raman (PM):** Out of scope for v1: SMS notifications for loyalty events. Tomas, document the reason as TCPA scoping.

**[10:50:18] Diego Alvarez (FE):** In-app banners. Where? Account page only, or on the global header?

**[10:50:30] Priya Raman (PM):** Account page for v1. Global header banners need a separate design conversation about banner real estate.

**[10:50:48] Robert Kim (Finance):** Reporting. I need a monthly liability report: total points outstanding, dollar value, change versus last month, and a breakdown by tier. Lin, can you scope a Power BI dashboard?

**[10:51:14] Lin Zhao (Data):** Yes. ACTION: Lin to deliver a Power BI liability dashboard with monthly snapshots, refreshed daily, by launch readiness review.

**[10:51:34] Robert Kim (Finance):** Also, an annual liability snapshot for audit, locked at year-end close. That can be a static export of the ledger.

**[10:51:54] Hana Sato (BE):** Easy, the ledger is append-only so any historical query is reproducible. We need the system to support point-in-time balance queries. I will add that as an API.

**[10:52:18] Priya Raman (PM):** Internationalization. Launch is US only. Robert, currency to points conversion for EU is your concern?

**[10:52:36] Robert Kim (Finance):** Yes. If we expand to EU, we either run a parallel program in euros at a different conversion rate, or we normalize everything to USD-equivalent at order time and accept FX noise. Both are fine, but the choice affects the data model. I would prefer per-region programs with their own conversion rates.

**[10:53:08] Tomas Becker (Security):** And from a compliance standpoint, we should design the system to be GDPR-correct from day one, even though we launch US first. Retrofitting GDPR after launch is more painful than building it in. The split PII model I proposed is part of that.

**[10:53:38] Priya Raman (PM):** Agreed. Captured as a non-functional requirement: the system must be designed to support GDPR-compliant operation from day one, even though initial launch is US only.

**[10:54:00] Priya Raman (PM):** Out of scope for v1: EU launch, multi-currency conversion, region-specific tier thresholds. v1 is US dollars only.

**[10:54:20] Marcus Weller (Eng Lead):** Rollout. I want to use a feature flag with percentage rollout, soft launch at five percent of users, then twenty five, then one hundred, with at least one week between gates and a documented rollback plan.

**[10:54:48] Marcus Weller (Eng Lead):** And here is a real dependency. We do not currently have a unified feature flag system across services. Frontend uses LaunchDarkly, backend uses an in-house config service. For loyalty to gate consistently, both client and server need to read the same flag with the same user bucketing.

**[10:55:24] Hana Sato (BE):** That is a platform-level problem, not a loyalty problem. But it lands on us if we are first. I would propose that loyalty backend uses LaunchDarkly directly for this rollout, even though it is a deviation from our backend norm. We can revisit the platform decision later.

**[10:56:00] Marcus Weller (Eng Lead):** Acceptable. ACTION: Marcus to coordinate with Platform on a one-off LaunchDarkly integration for the loyalty backend, scoped only to the rollout flag, by end of June.

**[10:56:28] Priya Raman (PM):** Migrations. Hana, zero-downtime?

**[10:56:36] Hana Sato (BE):** All schema changes will be additive: new tables, new columns with defaults, new indexes built concurrently. No destructive migrations. The existing user table gains a single nullable foreign key to loyalty_account, which can be added online. The points_ledger and loyalty_account tables are net new. We need the system to deploy with zero downtime against the existing checkout flow.

**[10:57:18] Priya Raman (PM):** Captured as a non-functional requirement: zero-downtime deployment, additive schema changes only.

**[10:57:36] Priya Raman (PM):** Performance. What latency budgets are we committing to?

**[10:57:48] Hana Sato (BE):** The points-quote endpoint is on the cart page critical path. I would commit to p99 under one hundred milliseconds. The redemption-apply endpoint at checkout, p99 under two hundred milliseconds. The account-page balance fetch, p99 under three hundred milliseconds since it does more aggregation. These are server-side latencies, excluding network.

**[10:58:24] Diego Alvarez (FE):** Checkout cannot regress. Today our checkout server-side budget is six hundred milliseconds end to end. Adding two hundred ms for loyalty would blow that, so we either parallelize the redemption call with other checkout work, or we cache aggressively.

**[10:58:54] Hana Sato (BE):** Parallelize. The redemption call does not depend on shipping or tax computation, so it can run concurrently. Diego, we will design the checkout pipeline together.

**[10:59:18] Priya Raman (PM):** Captured non-functional requirements: p99 latency budgets as Hana described. Checkout end-to-end p99 must not regress.

**[10:59:42] Priya Raman (PM):** I want to start landing this. Let me see if I have caught everything for v1 scope. Marcus, anything I am missing?

**[10:59:58] Marcus Weller (Eng Lead):** Two things. First, error handling on the redemption path. If the loyalty service is down at checkout, do we block the order or let it through without redemption? My strong preference is "let it through without redemption, log loudly." Loyalty must never block a sale.

**[11:00:30] Priya Raman (PM):** Strongly agree. Captured: loyalty service unavailability must degrade gracefully and never block an order.

**[11:00:44] Marcus Weller (Eng Lead):** Second thing. Observability. I want metrics on every ledger entry type, every redemption attempt with success and failure reasons, and alerting on anomalous redemption velocity. That is part of fraud detection but also part of basic ops hygiene.

**[11:01:14] Priya Raman (PM):** Captured.

**[11:01:20] Aisha Bello (Customer Success):** One callback to Hana's earlier point about ordering. When customers see "points earned" on their order confirmation email, the number must match what they see on the account page two days later. Today, we have a known issue where order confirmation emails sometimes show provisional totals that get corrected later. Loyalty cannot have that bug. Whatever we email must be the final, claw-back-aware number.

**[11:01:58] Hana Sato (BE):** Right, and the way to enforce that is to send the confirmation email only after the order_paid event has produced its ledger entry. Today the email goes on order_created, which is too early. We need the system to defer the loyalty portion of the email until after the ledger entry is written.

**[11:02:32] Marcus Weller (Eng Lead):** That might mean two emails: order confirmation immediately, and a separate "points earned" notification after settlement. Or it means delaying the existing email. I would rather a separate notification.

**[11:03:00] Priya Raman (PM):** Open question parked: single email with deferred send, versus two-email pattern. ACTION: Aisha and Diego to user-test both patterns by mid-July.

**[11:03:24] Tomas Becker (Security):** Last security item from me. The points_quote endpoint is an unauthenticated read for cart visitors who are not logged in. Wait, actually, can it be unauthenticated?

**[11:03:48] Hana Sato (BE):** It must be authenticated. Points quote is per-user because the user's tier multiplier matters. Unauthenticated callers see no points. The PDP and cart should display points only for logged-in users.

**[11:04:14] Diego Alvarez (FE):** Confirmed, that is the design. Anonymous users see no points messaging anywhere.

**[11:04:28] Tomas Becker (Security):** Good. Then we also need rate limiting on the points-quote endpoint, since authenticated does not mean trusted. I would suggest sixty requests per minute per user.

**[11:04:54] Priya Raman (PM):** Captured.

**[11:05:08] Priya Raman (PM):** Let me try to summarize before we close. v1 includes: three tiers based on trailing twelve month spend with a thirty day grace period on tier drop; one point per dollar earn with bonus categories and promo multipliers; sign-up and referral bonuses with velocity caps; redemption at five hundred points minimum applied at checkout, stackable with promo codes, after promos and before tax; expiration after twenty four months of inactivity with three warning emails and a twelve month CS-recoverable window; account page and checkout UI surfaces with WCAG 2.1 AA compliance; CS read-only ledger plus single-adjust action with audit logging; analytics events for points_earned, points_redeemed, tier_changed, plus a five percent holdout; per-account daily redemption cap and rate limits on critical endpoints; monthly liability dashboard; feature flag controlled rollout at five, twenty five, one hundred percent.

**[11:06:18] Priya Raman (PM):** Out of scope for v1: review-writing bonuses, SMS notifications, EU launch, PDP points display, automated GDPR export, advanced fraud heuristics beyond per-account caps, free returns at Platinum.

**[11:06:48] Priya Raman (PM):** Open questions to resolve before spec lock: free shipping policy at Platinum, redemption threshold at five hundred versus one thousand, pricing pipeline ordering with tax confirmation, backfill of historic spend, single versus dual confirmation email pattern.

**[11:07:18] Priya Raman (PM):** Action items, by owner. Tomas: data classification matrix and audit log schema by end of June. Lin: shipping subsidy model, redemption threshold model, DPA confirmation, and measurement plan, dates as discussed. Robert: tax team consultation on pricing pipeline. Diego: Figma designs by next Friday and a11y review by mid-July. Marcus: LaunchDarkly integration coordination by end of June. Aisha and Diego: user testing on email patterns by mid-July. I will compile these into the project tracker after the meeting.

**[11:08:00] Priya Raman (PM):** Next session is one week from today, same time, where we lock the open questions and start drafting the functional spec. Hana, I would like a draft data model in Confluence by then. Diego, designs in Figma. Lin, the cost model. Anything else?

**[11:08:32] Hana Sato (BE):** ACTION: Hana to publish a draft data model and API contract for loyalty_account, points_ledger, and the points-quote endpoint, by next Wednesday.

**[11:08:54] Marcus Weller (Eng Lead):** I will have a phasing proposal showing v1, v1.1, and v2 boundaries by next Wednesday as well, so we can argue about the cut line one more time.

**[11:09:14] Priya Raman (PM):** Perfect. Thanks everyone, this was a productive ninety minutes. I will send the recap email by end of day.

**[11:09:32] Robert Kim (Finance):** Thanks, Priya.

**[11:09:36] Aisha Bello (Customer Success):** Thanks all.

**[11:09:40] Diego Alvarez (FE):** Bye.

## Decisions Captured
- Three tier model: Silver, Gold, Platinum, qualified on trailing twelve month paid-order spend, with a thirty day grace period at the higher tier following a return that drops a customer below threshold.
- Earn rate of one point per dollar by default, with bonus categories, event-based promo multipliers, sign-up bonus, and referral bonus with velocity caps. Review-writing bonuses are out of scope for v1.
- Redemption applied at checkout as a line-item discount, one cent per point, stackable with promo codes; pricing pipeline order is subtotal, then promo codes, then loyalty redemption, then tax, then shipping, pending tax team confirmation.
- Points expire after twenty four months of account inactivity with warning emails at ninety, thirty, and seven days, and a twelve month CS-recoverable window after expiration.
- Points ledger is append-only and immutable, retained for at least seven years, with PII split into a separate table to support GDPR Article 17 erasure without breaking financial integrity.
- Negative balances are permitted in the ledger after refund-driven claw backs; customer-facing balance is clamped at zero; every negative-balance transition generates an audit log entry.
- v1 CS tooling provides read-only ledger view plus a single adjust-balance action with required reason code and full audit logging; restore and bulk operations land in v1.1.
- Loyalty service unavailability must degrade gracefully and must never block order placement at checkout.
- Rollout via feature flag using LaunchDarkly for both client and server, with five, twenty five, then one hundred percent gates, plus a five percent holdout group for measurement.
- Out of scope for v1: SMS notifications, EU launch, PDP points display, free returns at Platinum, review-writing bonuses, advanced fraud detection beyond per-account daily caps.

## Action Items

| Owner | Action | Due |
|---|---|---|
| Tomas Becker | Draft data classification matrix for loyalty_account, points_ledger, and tier_history | Next Friday (2026-06-19) |
| Tomas Becker | Define audit log schema and access controls for CS adjustments | End of June 2026 |
| Lin Zhao | Model shipping subsidy cost at Platinum under unconditional vs threshold-gated policies | Next Wednesday (2026-06-17) |
| Lin Zhao | Model redemption volume at five hundred vs one thousand point thresholds | Next Friday (2026-06-19) |
| Lin Zhao | Confirm DPA coverage for loyalty event data with third-party processors | Next Friday (2026-06-19) |
| Lin Zhao | Draft measurement plan and five percent holdout design | End of June 2026 |
| Lin Zhao | Deliver Power BI monthly liability dashboard | Launch readiness review |
| Robert Kim | Consult tax team on US treatment of loyalty redemption in pricing pipeline | End of next week (2026-06-19) |
| Tomas Becker | Scope EU VAT implications of loyalty redemption | End of next week (2026-06-19) |
| Diego Alvarez | Deliver redemption widget Figma designs for desktop and mobile | Next Friday (2026-06-19) |
| Diego Alvarez | Schedule WCAG 2.1 AA accessibility review with consultant | Mid-July 2026 |
| Marcus Weller | Coordinate LaunchDarkly integration for loyalty backend rollout flag | End of June 2026 |
| Marcus Weller | Publish v1, v1.1, v2 phasing proposal | Next Wednesday (2026-06-17) |
| Aisha Bello and Diego Alvarez | User-test single vs dual confirmation email patterns | Mid-July 2026 |
| Hana Sato | Publish draft data model and API contract for loyalty_account, points_ledger, points-quote endpoint | Next Wednesday (2026-06-17) |
| Priya Raman | Send recap email and open project tracker entries for all action items | End of day 2026-06-10 |
