"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart2,
  TrendingUp,
  Wallet,
  Settings,
  Bot,
} from "lucide-react";

const NAV_ITEMS = [
  { href: "/trade/BTC%2FUSD", icon: BarChart2, label: "Trade" },
  { href: "/strategies", icon: Bot, label: "Strategies" },
  { href: "/portfolio", icon: Wallet, label: "Portfolio" },
  { href: "/settings", icon: Settings, label: "Settings" },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-14 bg-bg-secondary border-r border-border flex flex-col items-center py-4 gap-2 shrink-0">
      {NAV_ITEMS.map(({ href, icon: Icon, label }) => {
        const isActive = pathname.startsWith(href.split("%")[0]!);
        return (
          <Link
            key={href}
            href={href}
            title={label}
            className={`w-10 h-10 rounded-lg flex items-center justify-center transition-colors ${
              isActive
                ? "bg-accent-blue/20 text-accent-blue"
                : "text-text-muted hover:text-text-secondary hover:bg-bg-tertiary"
            }`}
          >
            <Icon size={18} />
          </Link>
        );
      })}
    </aside>
  );
}
