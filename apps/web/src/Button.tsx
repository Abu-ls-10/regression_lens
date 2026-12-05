// shadcn/ui button composition: Radix Slot + class-variance-authority.
import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";
import type { ButtonHTMLAttributes } from "react";
const variants = cva("button", {
  variants: {
    variant: { primary: "button-primary", secondary: "button-secondary" },
  },
  defaultVariants: { variant: "primary" },
});
export function Button({
  asChild = false,
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  asChild?: boolean;
  variant?: "primary" | "secondary";
}) {
  const Component = asChild ? Slot : "button";
  return <Component className={variants({ variant, className })} {...props} />;
}
