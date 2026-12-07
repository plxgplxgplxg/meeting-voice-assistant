import assert from "node:assert/strict";
import { test } from "node:test";
import {
  FALLBACK_PLANS,
  formatLandingPrice,
  resolveLandingPlans,
} from "../src/lib/landing-plans.ts";

test("the static plans cover loading and failure", () => {
  assert.deepEqual(
    resolveLandingPlans(undefined).map((plan) => plan.slug),
    ["free", "pro", "business"]
  );
  assert.deepEqual(resolveLandingPlans([]), resolveLandingPlans(undefined));
});

test("api plans replace the fallback, cheapest first, without inactive ones", () => {
  const [free, pro] = FALLBACK_PLANS;
  const plans = resolveLandingPlans([
    { ...pro, price_amount: 129000 },
    { ...free, is_active: false },
    { ...free, slug: "starter", price_amount: "0" as unknown as number },
  ]);
  assert.deepEqual(
    plans.map((plan) => plan.slug),
    ["starter", "pro"]
  );
});

test("prices are grouped the Vietnamese way", () => {
  assert.equal(formatLandingPrice(0), "0");
  assert.equal(formatLandingPrice("99000.00"), "99.000");
  assert.equal(formatLandingPrice(299000), "299.000");
});
