# 暖纸研报 · Deep Research Reports

> 个人深度调研报告归档库 · 全站 UI 与交互基于 [《暖纸对话 · UI 与交互设计指导手册 v2.0》](./docs/%E6%9A%96%E7%BA%B8%E5%AF%B9%E8%AF%9D_UI%E4%B8%8E%E4%BA%A4%E4%BA%92%E8%AE%BE%E8%AE%A1%E6%8C%87%E5%AF%BC%E6%89%8B%E5%86%8C_v2.md) 构建，每份报告同步保存 **暖纸对话交互版 HTML**、**结构化数据 `data.json`** 与 **Markdown 原文**。

- **在线归档首页（GitHub Pages）**：https://helozhow1.github.io/deep-research-reports/
- **UI 与交互设计指导手册（背景资料）**：[`docs/暖纸对话_UI与交互设计指导手册_v2.md`](./docs/%E6%9A%96%E7%BA%B8%E5%AF%B9%E8%AF%9D_UI%E4%B8%8E%E4%BA%A4%E4%BA%92%E8%AE%BE%E8%AE%A1%E6%8C%87%E5%AF%BC%E6%89%8B%E5%86%8C_v2.md)

---

## 报告索引

| 日期 | 报告标题 | 分类 | 字数 | 阅读入口 |
| --- | --- | --- | --- | --- |
| 2026-12-01 | [理工科与工程师背景者的 3 个月文艺文字创作转型方案：认知重构、系统书单与刻意练习蓝图](./reports/2026-12-01-stem-to-literary-writing-3month-plan/report.md) | 写作与人文跨界 | ~15,200 字 | [暖纸交互版 (在线)](https://helozhow1.github.io/deep-research-reports/reports/2026-12-01-stem-to-literary-writing-3month-plan/) · [HTML](./reports/2026-12-01-stem-to-literary-writing-3month-plan/index.html) · [Markdown](./reports/2026-12-01-stem-to-literary-writing-3month-plan/report.md) |

---

## 仓库结构

```text
deep-research-reports/
├── README.md                                        # 调研报告总目录与构建说明
├── index.html                                       # 暖纸风格归档首页（适配 GitHub Pages，支持本地关键词检索与深浅色切换）
├── docs/
│   └── 暖纸对话_UI与交互设计指导手册_v2.md            # 《暖纸对话》UI 与交互设计指导手册（含锁定引擎、校验协议与设计规范）
├── scripts/
│   ├── build.py                                     # 数据校验、原文覆盖率检查与单文件 HTML 构建脚本（仅用 Python 标准库）
│   └── check.py                                     # Playwright 浏览器端到端验收脚本
└── reports/
    └── YYYY-MM-DD-<topic-slug>/
        ├── report.md                                # 结构化 Markdown 调研原文
        ├── data.json                                # 遵循《暖纸对话》第 2 部分数据协议的章节化数据
        └── index.html                               # 由 scripts/build.py 注入锁定引擎生成的暖纸对话单文件 HTML
```

---

## 新增一份深度调研报告

1. 在 `reports/YYYY-MM-DD-<slug>/` 下放入 `report.md` 原文，并按设计手册第 0–3 部分整理出 `data.json`。
2. 运行构建与严格校验脚本（校验数据结构、引擎指纹与原文逐片段覆盖率）：

```bash
python3 scripts/build.py \
  docs/暖纸对话_UI与交互设计指导手册_v2.md \
  reports/YYYY-MM-DD-<slug>/data.json \
  --source reports/YYYY-MM-DD-<slug>/report.md \
  --strict \
  -o reports/YYYY-MM-DD-<slug>/index.html
```

3. 在根目录 `index.html` 的 `REPORTS` 数组与本 `README.md` 索引表中追加一条记录，提交并推送至 `main` 分支即可自动更新 GitHub Pages。
