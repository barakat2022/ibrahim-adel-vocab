import type { ReactNode } from "react";

export default function Badge({
  children,
  tone = "default",
}: {
  children: ReactNode;
  tone?: "default" | "accent";
}) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}
