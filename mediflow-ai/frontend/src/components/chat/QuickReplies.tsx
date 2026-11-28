import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

export function QuickReplies({
  options,
  onSelect,
  disabled,
  className,
}: {
  options: string[];
  onSelect: (text: string) => void;
  disabled?: boolean;
  className?: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className={cn("flex flex-wrap gap-1.5", className)}
    >
      {options.map((option) => (
        <button
          key={option}
          type="button"
          onClick={() => onSelect(option)}
          disabled={disabled}
          className="rounded-full border border-teal-200 bg-white px-3 py-1.5 text-[11px] font-semibold text-teal-700 transition hover:-translate-y-0.5 hover:border-teal-300 hover:bg-teal-50 disabled:pointer-events-none disabled:opacity-50"
        >
          {option}
        </button>
      ))}
    </motion.div>
  );
}
