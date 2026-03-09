"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/dashboard", label: "仪表盘" },
  { href: "/hotspots", label: "热点池" },
  { href: "/projects", label: "项目管理" },
  { href: "/review", label: "审核工作台" },
  { href: "/publish", label: "发布管理" },
  { href: "/insights", label: "效果洞察" },
  { href: "/settings", label: "设置" },
];

export default function Nav() {
  const pathname = usePathname();

  return (
    <nav className="bg-white shadow-sm border-b">
      <div className="max-w-7xl mx-auto px-4 py-3 flex items-center gap-8">
        <Link href="/" className="text-xl font-bold text-indigo-600">
          Manju
        </Link>
        {NAV_ITEMS.map((item) => {
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link
              key={item.href}
              href={item.href}
              className={
                active
                  ? "text-indigo-600 font-medium"
                  : "text-gray-600 hover:text-gray-900"
              }
            >
              {item.label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
