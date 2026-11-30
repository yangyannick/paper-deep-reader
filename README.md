# paper-deep-reader

**简体中文** | [English](README.en.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-4A7C7E.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Version-v2.5-6B7F82.svg)](#工作流与目录结构)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Claude_Code_%7C_Codex_%7C_Cursor_%7C_Antigravity-B86B52.svg)](#快速开始)
[![Output](https://img.shields.io/badge/Output-Offline_Single--File_HTML-5E8C61.svg)](#效果预览)

**一个面向科研论文深度精读的 Agent Skill，把学术论文变成可替代原文的离线交互式精读网页。**

输入本地 PDF、arXiv、开放获取 DOI、Zotero 文献或 Markdown / LaTeX 文稿，自动对照原文核查公式、图表与数据，生成单个双击即开的 HTML 长文——不省略细节、低幻觉，内置原图拆解、公式查符号、高亮批注与交互演示，让难啃的论文一眼读透。

---

## 效果预览

- **在线交互预览（GitHub Pages）**：[Vaswani et al. (2017) *Attention Is All You Need* 中文完整精读](https://yangyannick.github.io/paper-deep-reader/examples/vaswani-2017-attention-zh.html) · [English Version](https://yangyannick.github.io/paper-deep-reader/examples/vaswani-2017-attention-en.html)
- **原论文对照（开放获取）**：[Vaswani et al. (2017), *Attention Is All You Need*（NeurIPS 2017 / `arXiv:1706.03762v7`，15 页完整版含注意力可视化附录）](https://arxiv.org/abs/1706.03762)

示例基于 15 页完整版 `arXiv:1706.03762v7` 原生生成（完整包含全部 5 幅原文图、4 张原文表与附录），内置离线公式字体（中文单文件 `1.80 MB`、英文 `1.73 MB`），双击即可断网阅读；直接将 `arXiv:1706.03762` 交给 `$paper-deep-reader` 即可复现。

| 刊物排版、核心速览与右侧悬浮符号表 | 公式交互演示、原位符号悬停与划词高亮 |
| :---: | :---: |
| ![刊物排版与右侧悬浮符号表](docs/images/preview-zh-hero.png) | ![公式交互演示与原位符号悬停](docs/images/preview-zh-interactive.png) |
| **高清原图与右侧「📌 悬浮查看」读图指南** | **矢量统计图、页边旁注与交互数据表** |
| ![高清原图与右侧悬浮读图指南](docs/images/preview-zh-reading-tools.png) | ![矢量统计图、页边旁注与交互数据表](docs/images/preview-zh-charts-table.png) |

**三套阅读主题一键切换（暖纸 · 白底 · 深色，深色模式下打印自动还原为白底）**

![暖纸、白底、深色三套阅读主题对比](docs/images/preview-zh-themes.png)

---

## 核心特性

- **完整忠实原文，尽量压低幻觉**：保留原文每一节、公式、图表、脚注与附录（次要大段可折叠），生成时逐页转图核对原论文内容，并自动清点原文图表与公式符号，尽量避免编造和漏讲。
- **原图高清保留 + 悬浮对照拆解**：数据图重绘为清晰矢量图，架构图、实验通路等原图高清保留并配逐框读图指南；看大图时可点 **📌 悬浮查看** 把说明钉在右侧对照，放大灯箱内也支持边缩放边展开说明。
- **公式悬停查符号，随时可开关**：鼠标悬停在公式上即可查看符号含义，顶栏提供一键开关（不想被打扰时随时关闭）；宽屏右侧还可展开不遮挡正文的悬浮符号表并实时检索。
- **三套阅读主题 + 高亮批注工作台**：提供暖纸、白底、深色三套主题与字号调节，支持三色划词高亮、宽屏页边旁注、图框批注与 Markdown 一键导出（导出后可直接贴给 AI 继续追问）。
- **图文拆解、折叠手算与交互演示各司其职**：静态机制图、默认折叠的小规模手算推演，以及基于论文公式实时计算的交互演示各司其职；只为真正难懂的地方做交互，拒绝套模板和无意义动效。
- **多源直读 + 离线单文件 + 自动检查**：零插件支持本地 PDF、arXiv、开放获取 DOI 与 Zotero 7–10；默认内联离线 KaTeX 字体，双击单个 `.html` 即可断网打开；交付前自动做静态核查并在真实浏览器中打开截图检查排版与交互。

---

## 定位对比

不同于只做摘要提炼、套壳教学或依赖本地服务的阅读工具，`paper-deep-reader` 面向的是**可替代原文 PDF 的离线交互精读工作台**：

| 对比维度 | 摘要 / Markdown 笔记类 | 课程化 / 模板化 HTML 类 | 本地 Web 服务 / Bridge 类 | **paper-deep-reader** |
| :--- | :---: | :---: | :---: | :--- |
| **定位与完整度** | 提炼摘要或结构化笔记 | 改写为固定模块教学课 | 摘要 + 本地网页浏览 | **忠实覆盖全文、图表与附录，正文与辅读清晰分离** |
| **阅读视觉与主题** | 纯文本 / 默认样式 | 单一或浅深双色 | 依赖前端框架服务 | **暖纸 / 白底 / 深色三套主题 + 深色打印还原纸面** |
| **公式符号体验** | 文字罗列或静态术语表 | 静态公式拆解 | 基础公式渲染 | **公式悬停查符号 + 顶栏一键开关 + 右侧悬浮表 + 漏讲检查** |
| **原图阅读与灯箱** | 无图或裸贴截图 | 偏手绘示意 SVG | 基础图片预览 | **高清原图逐框拆解 + 右侧悬浮对照 + 灯箱内同步看说明** |
| **划词高亮与批注** | 依赖外部笔记软件 | 通常无内置批注 | 需常驻本地桥接进程 | **三色划词高亮 + 宽屏页边旁注 + Markdown 一键导出** |
| **交互与手算辅助** | 无 | 固定题型 / 模板组件 | 少量脚本或 Jupyter | **按论文难点定制、基于公式实时计算，并与折叠手算分离** |
| **部署与离线归档** | 纯文本文件 | 多依赖在线字体 CDN | 需启动本地 Web/Python 服务 | **默认内联离线 KaTeX，单个 HTML 双击即用、零服务端** |
| **防幻觉与质检** | 无 | 无或仅文本检查 | 无 | **逐页转图核对原文 + 静态漏项检查 + 浏览器实测截图复核** |

---

## 快速开始

### 1. 安装 Skill

兼容 **Claude Code**、**Codex**、**Cursor**、**Antigravity** 及支持 Agent Skills 规范的助手：

```bash
# 方式一：通过 skills CLI 安装
npx skills add yangyannick/paper-deep-reader

# 方式二：直接克隆到本地 skills 目录
git clone https://github.com/yangyannick/paper-deep-reader.git ~/.agents/skills/paper-deep-reader
```

> 本 Skill 默认配置为显式触发，不会在你随口询问论文问题时误启动。使用时在提示词中提及 `paper-deep-reader` / `$paper-deep-reader`，或明确要求生成交互式 HTML 精读页面即可。

### 2. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

- **核心依赖**：`pymupdf`、`matplotlib`、`numpy`、`pillow`（用于 PDF 渲染、原图裁切与矢量统计图）。论文拉取脚本 `scripts/fetch_paper.py` 仅使用 Python 标准库，无额外依赖。
- **可选质检环境**：Node.js（用于 `node --check` 校验内联 JS 语法）及本机 Chrome / Chromium / Edge（自动探测，用于在浏览器中实际打开页面做交互点击测试与整页截图检查）。

---

## 支持的输入源

| 输入方式 | 额外插件 | 说明 |
| :--- | :---: | :--- |
| **本地 PDF**（`path/to/paper.pdf`） | 不需要 | 默认离线入口，全页转 150 DPI 核验图并提取原文图表清单。 |
| **arXiv ID / 链接**（`1706.03762` 等） | 不需要 | 内置 `scripts/fetch_paper.py` 自动拉取元数据并下载完整版 PDF。 |
| **开放获取 DOI**（`10.1051/...`） | 不需要 | 查 Crossref 书目信息，并依次从 OpenAlex、Europe PMC、Semantic Scholar、可选 Unpaywall 获取合法 OA PDF。 |
| **付费墙 DOI**（`10.1109/...`） | 不需要 | 仅保存书目元数据并停下提示提供本地 PDF 或 Zotero 条目（退出码 `2`），不凭摘要硬编，也不调用灰色源。 |
| **Zotero 7+ 本地文献库** | 不需要 | 兼容 Zotero 7 / 8 / 9 / 10，支持 `zotero://` 链接（含附件与群组库）、标题搜索或条目 Key；自动绕过系统代理并适配自定义端口、数据目录与已链接附件根目录。若已装 `zotero-cli` / `zotero-mcp` 也可直接复用。 |
| **Markdown / LaTeX 文稿** | 不需要 | 单篇文稿或带配图（PNG / SVG）的论文目录均可直接读取，无需先编译 PDF，还能顺带核查符号遗漏与图文数据口径偏差。 |

---

## 使用示例

### 在对话中调用

**1. 一句话直接精读（arXiv 论文，零配置自动出全套）**
```text
使用 $paper-deep-reader 精读 arXiv:1706.03762
```

**2. 开放获取 DOI（按需补充侧重点）**
```text
使用 $paper-deep-reader 精读 DOI 10.1051/0004-6361/201629565（Dysco），重点拆解量化抖动误差公式并配交互式参数对比演示。
```

**3. 跨学科论文（社科 / 生物医学 / 物理实验等）**
```text
使用 $paper-deep-reader 精读 ./papers/policy-did-2024.pdf，重点理清因果识别假设、核心回归系数的现实含义与外推适用边界。
```

**4. 从 Zotero 读取文献并融合个人研究方向**
```text
使用 $paper-deep-reader 读取我 Zotero 里的《Attention Is All You Need》，结合我的已有笔记，并在文末分析迁移到长序列时序建模时的瓶颈与适配方向。
```

**5. 精读 Markdown / LaTeX 论文文稿（无需 PDF）**
```text
使用 $paper-deep-reader 读取 ./docs/paper 下的论文文稿与配图，生成精读 HTML，并核对全文符号与图文数据口径是否一致。
```

**6. 输出全英文版**
```text
Use $paper-deep-reader on arXiv:1706.03762 and write the entire standalone interactive HTML monograph in English.
```

### 独立运行内置脚本（CLI）

```bash
# 1. 拉取论文元数据与 PDF（arXiv / OA DOI / Zotero 7+）
python scripts/fetch_paper.py --source 1706.03762 --out ./temp/demo
python scripts/fetch_paper.py --source 10.1051/0004-6361/201629565 --out ./temp/demo
python scripts/fetch_paper.py --zotero-query "Attention Is All You Need" --out ./temp/demo

# 2. 提取全文、页索引、原文图表清单（source_inventory.json）与全页 150 DPI 核验图
python scripts/extract_pdf.py --pdf ./temp/demo/paper.pdf --out ./temp/demo

# 3. 组装单文件 HTML（默认内联本地离线 KaTeX；仅需网页托管瘦身时可加 --cdn-katex）
python scripts/assemble_html.py --title "Demo" --body ./temp/demo/body.html --out ./temp/demo/out.html \
  --frag WIDGET_1=./temp/demo/widget_1.html --svg SVG_PLOT1=./temp/demo/plot1.svg \
  --img IMG_FIG1=./temp/demo/crops/fig1.png --extra-js ./temp/demo/widget_1.js

# 4. 静态检查（KaTeX、重复 ID、交互绑定、原文图表覆盖、公式符号遗漏检查、JS 语法）
python scripts/qa_static.py examples/vaswani-2017-attention-zh.html --inventory ./temp/demo/source_inventory.json

# 5. 无头浏览器整页截图、交互点击测试与排版检查
python scripts/qa_browser_shots.py --html examples/vaswani-2017-attention-zh.html --out ./temp/demo/qa_shots
```

---

## 工作流与目录结构

整体按四步推进：**① 逐页核对原论文与盘点图表** → **② 忠实正文编撰与难点辅读设计** → **③ 原图拆解、矢量绘图、交互演示与单文件组装** → **④ 静态漏项检查 + 浏览器实际打开截图复核**。

```text
paper-deep-reader/
├── SKILL.md                           # v2.5 主工作流（原文/辅读分离、难点诊断、模块化生成与双层质检）
├── agents/
│   └── openai.yaml                    # Codex 显式调用配置
├── assets/
│   ├── theme-morandi.css              # 暖纸/白底/深色三套主题、弹性排版、悬浮轨与深色打印还原样式
│   ├── widgets.js                     # 悬停提示开关、悬浮符号表与图解、高亮旁注、交互表、步进与缩放灯箱
│   ├── morandi-academic.mplstyle      # 配色统一的 Matplotlib 学术样式
│   └── katex/                         # 精简离线 WOFF2 KaTeX 字体与脚本（默认内联）
├── references/
│   ├── academic-writing-guide.md      # 正文/辅读分离、符号交代完整度、折叠手算与跨学科写作规范
│   ├── diagram-and-layout-guide.md    # 读图指南、交互演示准入标准与组件样式速查
│   └── plotting-guide.md              # 统计图重绘 vs 原图裁剪规则与绘图自检清单
├── scripts/
│   ├── fetch_paper.py                 # 零依赖拉取器（arXiv / OA DOI / PDF URL / Zotero 7+）
│   ├── extract_pdf.py                 # PyMuPDF 文本提取、150 DPI 核验图与原文图表清单
│   ├── assemble_html.py               # 单文件 HTML 组装器（组件拼装、图文内联、默认离线 KaTeX）
│   ├── qa_static.py                   # 静态检查（公式、ID、交互绑定、图表与公式符号覆盖、JS 语法）
│   └── qa_browser_shots.py            # 无头浏览器 1440px 截图、点击交互测试与排版异常检查
├── docs/images/                       # README 中英文展示截图与三主题对比图
├── examples/
│   ├── vaswani-2017-attention-zh.html # 中文离线单文件 HTML 示例（Attention Is All You Need, arXiv v7）
│   └── vaswani-2017-attention-en.html # English offline standalone HTML demo (Attention Is All You Need, arXiv v7)
├── requirements.txt
├── README.md                          # 简体中文文档（默认）
├── README.en.md                       # English documentation
└── LICENSE                            # MIT
```

---

## 常见问题

- **为什么某些 DOI 会返回 `PAYWALL_OR_NO_OA_PDF`？**  
  订阅制期刊不通过公开接口提供全文 PDF。`fetch_paper.py` 只查询合法开放获取源，不会接入灰色镜像，也不允许模型仅靠摘要推测公式和数据；遇到此类论文直接传本地 PDF 或从 Zotero 读取即可。设置 `UNPAYWALL_EMAIL=you@example.com` 可额外启用 Unpaywall 检索机构库与作者预印本。
- **如何开启 Zotero 7+ 本地 API？**  
  打开 Zotero（7 / 8 / 9 / 10 通用）→ **设置 → 高级**（杂项 / 常规）→ 勾选「允许此计算机上的其他应用程序与 Zotero 通讯」。脚本会自动绕过系统代理并探测本机配置，支持自定义数据目录、已链接附件根目录与 `zotero://` 链接；若改过默认端口，也可设置 `ZOTERO_LOCAL_URL` 或传入 `--zotero-url`。
- **生成的 HTML 完全断网也能看吗？**  
  **默认即 100% 离线可用**。样式、交互脚本、矢量图、高清原图与精简版 KaTeX 字体全部打包在单个 `.html` 文件内，双击直接打开，不依赖本地进程或外网 CDN。仅当你要托管到网页且希望进一步缩小文件体积时，组装时传入 `--cdn-katex` 即可。

---

## 致谢与开源协议

本仓库全部模板、样式表、脚本与规范文档均基于 [MIT License](LICENSE) 从零编写，部分设计思路受以下开源项目启发：
- 矢量机制图、联动高亮、步进回放与划词交互理念受 [`visual-explainer`](https://github.com/nicobailon/visual-explainer)（MIT）启发；
- 具象微算例与证据边界核查受学术论文深度 X-ray 精读工作流启发；
- 统计图“视觉论证优先 + 渲染—目视自检—修正”闭环受学术绘图工作流启发；
- 本地文献库联动兼容 Zotero 7+ Local API 与 [`zotero-mcp`](https://github.com/54yyyu/zotero-mcp)（MIT）。
