import { foldText } from "./text-fold.ts";

export interface AssistantRecipe {
  id: string;
  label_vi: string;
  label_en: string;
  group: "before" | "during" | "after" | "across";
}

/** Select recipes matching a slash command in either language or by ID. */
export function filterRecipes(recipes: readonly AssistantRecipe[], command: string): AssistantRecipe[] {
  const query = foldText(command.replace(/^\//, "").trim());
  return recipes.filter((recipe) => [recipe.id, recipe.label_vi, recipe.label_en]
    .some((label) => foldText(label).includes(query)));
}
