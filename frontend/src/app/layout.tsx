import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "后端代码变更风险分析与审查系统 · Prisk-System",
  description:
    "面向 Python（Django / DRF 与 FastAPI）后端仓库的静态代码变更风险分析与可解释复核系统（Prisk-System）",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
