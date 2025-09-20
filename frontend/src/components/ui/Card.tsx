import React from "react";
import { cn } from "@/lib/utils";

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "default" | "highlight" | "loading";
  children: React.ReactNode;
  className?: string;
}

export const Card = React.forwardRef<HTMLDivElement, CardProps>(
  ({ variant = "default", children, className, ...props }, ref) => {
    return (
      <div
        ref={ref}
        className={cn(
          "bg-card text-card-foreground rounded-lg border border-border shadow-sm p-6 transition-shadow duration-300 hover:shadow-lg",
          variant === "highlight" && "bg-primary text-primary-foreground border-primary hover:shadow-xl",
          variant === "loading" && "animate-pulse bg-muted text-muted-foreground border-muted cursor-wait",
          className
        )}
        {...props}
      >
        {children}
      </div>
    );
  }
);

Card.displayName = "Card";

export default Card;
