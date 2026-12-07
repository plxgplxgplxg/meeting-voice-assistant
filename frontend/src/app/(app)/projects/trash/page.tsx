import { redirect } from "next/navigation";

/** The project trash moved into the shared trash page. */
export default function ProjectTrashRedirect(): never {
  redirect("/trash?tab=projects");
}
