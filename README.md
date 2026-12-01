# Deep Research Reports

> 个人深度调研报告归档库 · 采用 **Claude Editorial** 视觉与排版规范，每份报告同步保存 **HTML 交互阅读版** 与 **Markdown 源文件**。

---

## 报告索引

| 日期 | 报告标题 | 分类 | 字数 | 格式 |
| --- | --- | --- | --- | --- |
| 2026-12-01 | [理工科与工程师背景者的 3 个月文艺文字创作转型方案：认知重构、系统书单与刻意练习蓝图](./reports/2026-12-01-stem-to-literary-writing-3month-plan/report.md) | 写作与人文跨界 | ~15,203 字 | [Markdown](./reports/2026-12-01-stem-to-literary-writing-3month-plan/report.md) · [HTML](./reports/2026-12-01-stem-to-literary-writing-3month-plan/index.html) |

---

## 目录规范

每新增一份深度调研报告，按 `YYYY-MM-DD-<slug>` 在 `reports/` 下建立独立目录：

```text
deep-research-reports/
├── README.md                          # 调研报告总目录（Markdown 索引）
├── index.html                         # 调研报告归档首页（适配 GitHub Pages）
└── reports/
    └── YYYY-MM-DD-<topic-slug>/
        ├── report.md                  # Claude 风格结构化 Markdown 报告
        └── index.html                 # 独立单文件 Claude 风格 HTML 报告（支持目录追踪、明暗切换、打印）
```

## 在线预览（GitHub Pages）

如在仓库 **Settings → Pages** 中将 Source 设为 `main` 分支根目录，即可直接通过浏览器美观阅读所有 HTML 报告与归档首页。
