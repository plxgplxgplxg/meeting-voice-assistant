import assert from "node:assert/strict";
import test from "node:test";
import { filterRecipes, type AssistantRecipe } from "../src/lib/assistant-recipes.ts";

const recipes: AssistantRecipe[] = [
  { id: "weekly", label_vi: "Tổng kết tuần", label_en: "Weekly recap", group: "across" },
  { id: "commitments", label_vi: "Cam kết của tôi", label_en: "My commitments", group: "across" },
];

test("matches folded slash commands and localized labels without switching recipe groups", () => {
  assert.deepEqual(filterRecipes(recipes, "/tong ket"), [recipes[0]]);
  assert.deepEqual(filterRecipes(recipes, "MY COMMIT"), [recipes[1]]);
  assert.deepEqual(filterRecipes(recipes, "/agenda"), []);
});
