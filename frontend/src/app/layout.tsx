import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Prisk v2.0 · 代码变更结构审计工作台",
  description: "基于局部 AST 与三态规则引擎的本地 Git 分支与 PR 风险复核工作台",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
