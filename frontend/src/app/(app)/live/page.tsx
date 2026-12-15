import { redirect } from "next/navigation";

/** Route the former recording entry point to the meeting dashboard. */
export default function LegacyLivePage(): never {
  redirect("/home");
}
