# 开发记录

## 2026-11-27

### 1. 修复入口文件宏定义未被识别的问题

**问题**

测试论文在入口文件 `paper.tex` 中定义了 `\Dataset`，章节中使用该宏，但生成的 `notation.md` 曾将它标记为手动输入。这是因为入口文件中的宏定义没有加入符号视图使用的宏定义集合。

**修改**

调整 `paper-compile/scripts/compile.py`，将 `paper.tex` 中解析出的宏定义加入符号映射；入口文件仍不作为正文扫描，也不列入 `file_map.md` 的章节文件。

**验证**

在测试论文中分别将宏定义放在 `paper.tex` 和外置 `commands.tex` 中，并运行编译脚本。两种情况下，`notation.md` 都将 `\Dataset` 识别为宏 `\Dataset`，展开形式为 `\mathcal{D}`。`file_map.md` 将 `commands.tex` 标记为宏文件，将章节文件标记为正文文件。

**涉及文件**

- `paper-compile/scripts/compile.py`
- `graduation/test-paper-prototype/`

### 2. 实现 G1 的 TODO 检查初版

**目标**

扫描 LaTeX 源文件中的配置标记 `TODO`，发现后报告文件、行号和原文依据。

**修改**

- 新增 `paper-compile/scripts/check_todos.py`，作为独立脚本运行，不由 `compile.py` 调用。
- 脚本扫描论文入口文件和已发现的 `.tex` 文件，并输出 JSON 检查结果，包含规则编号、级别、文件路径、行号和原文依据。
- 测试配置暂放在 `graduation/test-paper-prototype/.copilot/config/g1.json`，配置标记为 `TODO`；长期存放方案后续再确定。

**验证**

- 不含 TODO 时输出 `PASS`，扫描 3 个 `.tex` 文件，发现数为 0。
- 添加 TODO 后输出 `WARN`，正确定位到 `sections/introduction.tex` 第 3 行。
- 当日验证后移除了临时 TODO，测试论文恢复干净。

**涉及文件**

- `paper-compile/scripts/check_todos.py`
- `graduation/test-paper-prototype/.copilot/config/g1.json`
- `graduation/test-paper-prototype/sections/introduction.tex`

## 2026-11-28

### 1. 修复 G1 检查结果中的中文显示

**问题与修改**

在 Git Bash 中，TODO 检查结果里的中文原文证据显示异常。检查发现 Python 标准输出使用 GBK，而终端按 UTF-8 显示。在 `paper-compile/scripts/check_todos.py` 中将标准输出编码设为 UTF-8。

**验证**

临时加入 `% TODO: 检查中文输出` 后运行脚本，结果为 `WARN`，定位到第 3 行，中文证据显示正常。验证后删除临时行；随后按用户要求重新保留该 TODO，供继续测试使用。

### 2. 新增 G1 标签与引用检查

**检查内容**

新增 `paper-compile/scripts/check_references.py`，用于检查重复的 `\label`，以及没有对应标签定义的 `\ref`、`\eqref`、`\pageref`、`\autoref`、`\cref` 和 `\Cref`。脚本忽略注释和纯宏定义文件，输出包含规则编号、文件、行号和原文依据的 JSON 报告。

**验证**

- 测试论文没有标签问题时输出 `PASS`。
- 临时添加重复 `\label{sec:intro}` 和未定义的 `\ref{sec:missing}` 后，脚本分别以 `LABEL-001` 和 `REF-001` 报告问题，并正确定位行号。
- 验证后删除了临时标签和引用。
- 用户运行了 TODO 与引用检查脚本，确认中文证据显示正常，两个脚本均能按预期报告结果。

**说明**

TODO 脚本扫描入口文件及所有发现的 `.tex` 文件，包括宏文件；引用脚本跳过纯宏定义文件，以免把宏模板中的 `\ref{#1}` 误认为真实引用。因此两者的 `checked_files` 数量可能不同。

### 3. 新增并验证 G1 文献引用键检查

**目标**

检查正文中使用的常见引用命令是否能在 `.bib` 条目或 `\bibitem` 中找到对应键，并报告文件、行号和原文依据。

**修改**

- 新增独立脚本 `paper-compile/scripts/check_citations.py`，不由 `compile.py` 调用。
- 按入口文件 `paper.tex` 的直接装配顺序扫描正文文件，跳过未装配草稿和纯宏文件；入口文件只检查 `\begin{document}` 之后的内容。
- 支持配置中的常见引用命令，读取 `\bibliography`、`\addbibresource` 指定的 `.bib` 文件，并识别 `\bibitem` 与 BibTeX 条目键。
- 缺失引用键输出 `CITE-001`；配置、论文入口或 bibliography 文件不可读时输出 `ERROR`。报告为 JSON。
- 在测试论文侧的 `g1.json` 中增加引用命令配置。
- 静态检查时修正了入口文件跳过导言区后行号偏移的问题，保留原始行号坐标。

**验证状态**

- 有效引用键 `valid-key` 可在 `references.bib` 中找到，脚本输出 `PASS`，发现数为 0。
- 缺失引用键 `missing-key` 无对应条目，脚本输出 `FAIL`，以 `CITE-001` 正确定位到 `sections/introduction.tex` 第 7 行，并提供原文依据。
- 测试论文保留有效与缺失引用的组合样例，便于后续回归验证。

**涉及文件**

- `paper-compile/scripts/check_citations.py`
- `graduation/test-paper-prototype/.copilot/config/g1.json`

### 4. 统一 G1 检查脚本的结果约定

**修改**

- 三个检查脚本统一使用 `PASS`、`WARN`、`FAIL`、`ERROR` 状态；报告均包含 `checked_files`、`finding_count` 和 `findings`，执行错误时另含 `error`。
- TODO 标记保持 `WARN`；重复标签、未定义交叉引用和缺失文献键调整为 `FAIL`。
- 统一退出码：无发现返回 `0`，有任何检查发现返回 `1`，配置或执行错误返回 `2`。
- 三个入口统一捕获检查执行中的异常并输出 `ERROR` JSON，再返回 `2`，避免未预料到的普通运行异常落入 Python 默认退出码 `1`。
- 扫描范围仍由各检查规则决定，因此 `checked_files` 数量可以不同。

**验证状态**

- 用户逐一运行三个脚本验证发现问题的情况：TODO 检查输出 `WARN`，标签/交叉引用检查和文献引用检查输出 `FAIL`，三者退出码均为 `1`。
- 用户暂时移除测试问题后，三个脚本均输出 `PASS`，退出码均为 `0`；验证后恢复了 TODO、重复标签、未定义交叉引用和缺失引用键样例。
- 用户通过将 `PAPER_ROOT` 临时指向不存在的目录，验证三个脚本均输出 `ERROR` 并返回 `2`；该方式没有修改测试论文。

**涉及文件**

- `paper-compile/scripts/check_todos.py`
- `paper-compile/scripts/check_references.py`
- `paper-compile/scripts/check_citations.py`

### 5. 新增 G1 LaTeX 输入文件存在性检查

**目标**

检查活动论文装配链中的 `\input` / `\include` 目标是否存在，避免章节文件路径写错或文件缺失到编译时才发现。

**修改**

- 新增独立脚本 `paper-compile/scripts/check_inputs.py`，递归检查入口 `paper.tex` 引入的正文文件；检查注释时忽略 `%` 后内容，纯宏文件只检查其是否存在、不递归扫描宏定义体。
- 缺失目标以 `INPUT-001`、`FAIL` 报告来源文件、行号和原文依据；无问题时输出 `PASS`。遵循统一退出码：`0` 无问题、`1` 有发现、`2` 执行错误。
- 在测试论文 `paper.tex` 中加入 `\input{sections/missing-chapter}` 作为预期失败样例。

**验证状态**

- 用户取消注释缺失路径后运行脚本，输出 `FAIL`，以 `INPUT-001` 定位到 `paper.tex` 第 9 行，退出码为 `1`。
- 用户注释该路径后重跑，输出 `PASS`，退出码为 `0`。
- 测试行目前保持注释，避免测试论文因缺失章节文件而无法编译；需要复测失败场景时可取消该行注释。

**涉及文件**

- `paper-compile/scripts/check_inputs.py`
- `graduation/test-paper-prototype/paper.tex`

### 6. 规划下一条 G1 检查规则

当前讨论的候选规则是检查 `\includegraphics{...}` 指向的图片文件是否存在。首版计划只覆盖正文中写明的本地路径，图片路径相对于论文根目录解析，输出问题类型、文件、行号和原文依据；暂不支持宏变量路径、远程图片及复杂的 `\graphicspath` 搜索规则。测试时准备一个存在路径和一个缺失路径，分别验证 `PASS/0` 与 `FAIL/1`。

暂缓直接把 `notation.md` 的手写重复符号段落转换为 G1 告警，因为当前视图没有给出足够精确的源文件和行号；后续若做该规则，需要先明确如何提供可复核的位置证据。

**状态**：仅为后续计划，尚未实现。

## 2026-12-01

### 1. 新增 G1 图片文件存在性检查初版

**修改**

- 新增 `paper-compile/scripts/check_figures.py`，检查入口文件及直接装配的正文文件中的字面量 `\\includegraphics{...}` 路径。
- 已写明扩展名的路径按原路径检查；省略扩展名时按测试配置 `graphics_extensions` 中列出的扩展名查找。
- 缺失图片输出 `FIG-001/FAIL`，包含文件、行号和原文依据；遵循统一退出码 `PASS/0`、有发现 `/1`、执行错误 `ERROR/2`。
- 首版暂不检查宏生成的动态路径，也不解析 `\\graphicspath`。
- 测试论文增加一张 1×1 PNG 图片作为存在样例，并增加一个故意缺失的图片路径；配置中列出 `.pdf`、`.png`、`.jpg`、`.jpeg`、`.eps`。

**验证状态**

- 用户运行脚本验证：存在图片 `figures/pixel.png` 未误报，缺失图片 `figures/missing-plot` 以 `FIG-001` 定位到 `sections/introduction.tex` 第 8 行，结果为 `FAIL`、退出码 `1`。
- 用户临时移除缺失图片引用后复测，结果为 `PASS`、退出码 `0`。

**涉及文件**

- `paper-compile/scripts/check_figures.py`
- `graduation/test-paper-prototype/.copilot/config/g1.json`
- `graduation/test-paper-prototype/paper.tex`
- `graduation/test-paper-prototype/sections/introduction.tex`
- `graduation/test-paper-prototype/figures/pixel.png`

### 2. 为符号重复提示增加源位置并封装 G1 检查

**修改**

- `mathmode.py` 的 token 扫描现在保留 token 在 `.tex` 源文件中的行号；`notation.md` 的“手写符号与宏重复”条目显示首次出现的文件和行号。
- 新增独立脚本 `paper-compile/scripts/check_symbols.py`，读取重新生成的 `notation.md`，将重复符号提示转换为 `SYMBOL-001/WARN`，并输出源行证据。
- 在测试论文中加入手写 `\\mathcal{D}`，与宏 `\\Dataset` 的展开形式构成预期重复样例。
- 使用流程为先运行 `compile.py notation` 更新机器视图，再运行 `check_symbols.py`。

**验证状态**

用户首次运行 `compile.py notation` 时发现 `mathmode.py` 的缩进错误；已修正。用户随后运行符号检查，得到 `SYMBOL-001/WARN`，定位到 `sections/introduction.tex` 第 3 行，退出码为 `1`。用户临时移除手写符号后重跑，结果为 `PASS/0`。

### 3. 扩展 G1 标签与交叉引用检查

**修改**

- 扩展 `check_references.py`，新增 `REF-002`，对定义后从未被 `\\ref` 等命令使用的标签给出 `WARN`，并报告标签定义的位置。
- 现有重复标签和未定义引用仍为 `FAIL`；汇总状态按最高严重级别确定：存在 `FAIL` 时为 `FAIL`，只有 `WARN` 时为 `WARN`，没有发现时为 `PASS`。有任何发现均返回 `1`。
- 测试论文中增加对 `sec:intro` 的有效引用，并新增未被引用的 `fig:unused` 标签作为样例。

**验证状态**

用户运行脚本确认 `REF-002` 能报告未引用标签；在测试论文保留其他错误时，总体结果仍为 `FAIL/1`。仅有未引用标签时的 `WARN/1` 后续已单独验证，见第 5 节。

### 4. 扩展 G1 文献检查以报告未引用条目

**修改**

- 扩展 `check_citations.py`，新增 `CITE-002/WARN`：报告已声明 `.bib` 文件中未被正文引用的条目，并定位 `.bib` 文件及条目行。
- 将 `nocite` 加入测试配置；普通 `\nocite{key}` 会计为已使用，`\nocite{*}` 视为使用全部 bibliography 条目。
- 总体状态按严重级别聚合：存在 `FAIL` 时为 `FAIL`，只有警告时为 `WARN`，无问题为 `PASS`；统一退出码保持为 `0/1/2`。
- 测试 `references.bib` 新增未引用条目 `unused-key`。

**验证状态**

用户确认文献检查测试正常：缺失引用键仍报告 `CITE-001/FAIL`，未引用条目报告 `CITE-002/WARN`；移除缺失引用后，未引用条目警告可独立呈现。`\nocite{*}` 的特殊情况后续已单独验证，见第 5 节。

### 5. G1 边界验证补记（2026-12-01）

**用户验证结果**

- `\nocite{*}`：运行 `check_citations.py` 后，`unused-key` 不再触发 `CITE-002`；仍有故意缺失的 `missing-key`，因此总体为 `FAIL`，退出码 `1`。
- 仅 `REF-002`：临时注释重复标签和未定义引用后，脚本只报告 `fig:unused` 的 `REF-002/WARN`，总体 `WARN`，退出码 `1`。验证后已恢复这两个样例。
- 符号检查复核：用户重新运行 `compile.py notation` 成功（退出码 `0`）；`check_symbols.py` 报告预期的 `SYMBOL-001/WARN`，定位到 `sections/introduction.tex` 第 3 行，退出码 `1`。

**边界验证结果**

- 符号检查干净情况：临时注释手写 `\mathcal{D}` 样例后，用户运行 `check_symbols.py` 得到 `PASS`、发现数为 `0`、退出码 `0`；随后已恢复该样例。

### 6. `\include` 输入文件检查边界（已验证）

- 测试论文 `paper.tex` 新增一个指向存在文件 `sections/include-sample.tex` 的 `\include`，以及一个故意指向不存在文件 `sections/missing-include.tex` 的 `\include`。
- 用户运行 `check_inputs.py` 后只发现缺失目标 `sections/missing-include`，报告为 `INPUT-001/FAIL`；有效目标没有误报。用户紧接着读取 `$?` 确认脚本退出码为 `1`。验证后已将缺失目标命令注释，保留样例以免测试论文编译失败。
- 这些是测试夹具，不代表真实论文内容；正反样例与退出码均已由用户验证。

### 7. 图片路径省略扩展名边界（已验证）

- 测试论文 `sections/introduction.tex` 新增 `\includegraphics{figures/pixel}`，目标实际文件是 `figures/pixel.png`，并在源码注释中标明这是故意的正例。
- 原有故意缺失的 `figures/missing-plot` 保留为反例。
- 用户运行 `check_figures.py` 后只报告原有缺失图片 `figures/missing-plot`，省略扩展名的有效路径没有误报；状态 `FAIL`，退出码 `1`。正反样例验证通过。

### 8. 图片命令注释过滤边界（已验证）

- 在 `sections/introduction.tex` 增加注释中的故意缺失图片命令 `\includegraphics{figures/comment-missing}`。
- 用户运行 `check_figures.py` 后仍只报告活动命令中的 `figures/missing-plot`，没有报告注释中的 `figures/comment-missing`，退出码 `1`。注释过滤边界验证通过。

### 9. 文献引用命令批量覆盖（已验证）

- 在测试论文中为配置里的 `citep`、`citet`、`citealp`、`citealt`、`parencite`、`textcite`、`autocite` 各增加一个使用有效键 `valid-key` 的样例；原有 `cite` 与 `nocite` 样例保留。
- 另增加故意缺失的 `\citep{missing-key-command-test}`，用于确认命令能抽取并报告缺失键。
- 用户运行 `check_citations.py` 后恰好报告两个缺失键（原有 `missing-key` 和新增测试键），均为 `CITE-001/FAIL`；7 个命令中的有效键没有误报，且 `\nocite{*}` 继续抑制 `CITE-002`。退出码 `1`。批量命令覆盖验证通过。

### 10. 引用键列表与可选参数（已验证）

- 测试论文增加 `\cite{valid-key, missing-key-list-test}`，验证一条命令中的多个逗号分隔键都被提取。
- 增加 `\citep[see][p. 2]{valid-key}`，验证检查器会跳过一个或多个可选方括号参数，并读取最后的花括号键。
- 用户运行 `check_citations.py` 后恰好报告三个缺失键（原有 `missing-key`、命令测试键 `missing-key-command-test`、列表测试键 `missing-key-list-test`），均为 `CITE-001/FAIL`；有效键和带可选参数的键没有误报，退出码 `1`。列表拆分与可选参数边界验证通过。

### 11. 标签、引用与输入命令的注释过滤（已验证）

- 在测试论文的注释中加入故意无效的 `\label`、`\ref`、`\cite` 和 `\input` 命令，分别供 `check_references.py`、`check_citations.py`、`check_inputs.py` 检查是否忽略注释。
- `check_todos.py` 不纳入“注释应忽略”的预期：它的设计就是在注释中查 TODO 标记，现有中文 TODO 注释应继续被报告。
- 用户依次运行三个脚本确认：标签检查仍只有 3 项既有发现，文献检查仍只有 3 个既有缺失键，输入检查输出 `PASS`、发现数 `0`；注释里的无效命令均未增加发现。退出码分别为 `1`、`1`、`0`。

### 12. 新增 G1 图题检查 `FIG-002`（已验证）

- 新增独立脚本 `paper-compile/scripts/check_figure_captions.py`，检查入口及直接装配正文中的 `figure` / `figure*` 环境。
- 环境需含非空的完整 `\caption{...}`；支持 `\caption[短图题]{完整图题}`，空完整图题按缺失处理。缺失时报告 `FIG-002/WARN`，定位到 `\begin{figure}` 或 `\begin{figure*}` 所在行。脚本独立运行，发现时退出码 `1`，无发现 `0`，执行错误 `2`。
- 测试论文增加一个带可选短图题和非空完整图题的正例，以及一个空 `\caption{}` 的反例；两者都使用已有图片 `figures/pixel.png`，避免与 `FIG-001` 混淆。
- 用户运行 `check_figure_captions.py` 后仅对空图题的 `figure*` 报一条 `FIG-002/WARN`，定位到 `sections/introduction.tex` 第 30 行；带可选短图题的正例未误报。总体状态 `WARN`，退出码 `1`。验证通过。
- 报告文案调整：`has no non-empty caption` 改为简洁英文 `missing caption for figure` / `missing caption for figure*`，检查逻辑不变。
- 追加边界样例：在 `introduction.tex` 加入完全没有 `\caption` 命令的 `figure` 环境，图片仍使用已存在的 `pixel.png`。用户确认它与空 `\caption{}` 的 `figure*` 一样被正确识别。

### 13. 新增 G1 表格图题检查 `TABLE-001`（已验证）

- 新增独立脚本 `paper-compile/scripts/check_table_captions.py`，检查入口及直接装配正文中的 `table` / `table*` 环境。
- 规则要求非空的完整 `\caption{...}`，支持 `\caption[短标题]{完整标题}`；缺失时报告 `TABLE-001/WARN`，定位环境起始行。退出码约定为发现 `1`、无发现 `0`、执行错误 `2`。
- 测试论文增加一个带非空完整标题及可选短标题的 `table` 正例，以及一个缺少 `\caption` 的 `table*` 反例；两者包含简单 `tabular` 内容。
- 验证更新：用户运行 `check_table_captions.py` 后只得到一条 `TABLE-001/WARN`，定位到第 49 行的 `table*`；带短标题和非空完整标题的正例未误报。退出码 `1`，验证通过。

### 14. G1 检查脚本文档

- 更新 `paper-compile/scripts/README.md`，列出各独立 G1 脚本及用途，说明统一退出码，并补充 Git Bash 运行示例。
- 明确 `compile.py` 不会自动调用 G1 检查脚本；符号检查前需按需刷新 notation 视图。

### 15. 扩展文献检查：重复 BibTeX 键 `CITE-003`（已验证）

- 扩展现有 `check_citations.py`，对同一已声明 bibliography 中第二次及之后出现的 BibTeX 键报告 `CITE-003/FAIL`，定位重复定义所在行；不新增统一入口或合并脚本。
- 测试论文 `references.bib` 增加两条故意重复的 `duplicate-key` 条目。`\nocite{*}` 保留，避免未引用条目警告干扰本规则验证。
- 预期各重复定义中后出现的一条产生 `CITE-003/FAIL`；既有三个缺失引用仍产生 `CITE-001`，退出码 `1`。用户随后验证结果符合预期：
- 用户运行 `check_citations.py` 验证通过：报告 1 条 `CITE-003/FAIL`，定位到 `references.bib` 第 20 行的第二次 `duplicate-key` 定义；既有 3 条 `CITE-001` 仍正常报告。总发现数 4，退出码 `1`。`scripts/README.md` 已同步补充重复键检查说明。

### 16. 扩展文献检查：`@article` 必需字段 `CITE-004`（已验证）

- 经典 BibTeX `@article` 的必需字段为 `author`、`title`、`journal`、`year`；首版只检查这些字段，不检查 BibLaTeX 类型。
- 缺少或空字段报告 `CITE-004/WARN`。测试数据中完整条目补齐 `journal`；新增 `journal = {}` 的故意反例，并在正文引用该条目，避免未引用警告干扰。
- 预期只对 `incomplete-article` 报 `CITE-004/WARN`（字段 `journal`）；已有 `CITE-003` 重复键和三个 `CITE-001` 缺失键照常报告。
- 用户运行 `check_citations.py` 验证 `CITE-004`：`journal = {}` 被视为缺失，报告 `CITE-004/WARN`，定位到 `references.bib` 第 31 行；完整条目未误报。与既有发现合计 5 项，退出码 `1`。
- 字段读取改为允许常见的嵌套花括号；有效 `valid-key` 标题增加 `{LLM}` 保护写法，作为不应误报的测试样例。用户复核结果见下文。
- 用户复核嵌套花括号后，报告仍为预期 5 项：没有对含 `{LLM}` 的标题新增 `CITE-004`，空 `journal` 仍告警；退出码 `1`。嵌套花括号样例验证通过。

### 17. 新增标签前缀警告 `LABEL-002`（已验证）

- `check_references.py` 读取测试论文配置的非空 `label_prefixes` 列表；不以任一配置前缀开头的标签报告 `LABEL-002/WARN`。
- 测试配置允许 `sec:`、`fig:`、`tab:`、`eq:`。正文新增 `tab:prefix-ok` 正例和 `prefixmissing` 故意反例，两者均有对应引用，避免未引用标签警告干扰。
- 更新 `scripts/README.md` 和 `G1当前状态.md`。预期新增一条 `LABEL-002/WARN`，退出码 `1`。
- 用户确认 `LABEL-002` 正反样例检查无问题；配置前缀内标签通过，不符合配置的 `prefixmissing` 被报告。

### 18. 扩展待办标记检查（已验证）

- `check_todos.py` 对配置项按大小写不敏感的普通字面文本匹配，发现消息显示源码中实际命中的大小写文本；不把配置内容当正则表达式。
- 测试配置的 `todo_markers` 扩展为 `TODO`、`FIXME`、`TBD`、`[citation needed]`。
- 测试论文增加小写 `fixme`、混合大小写 `[Citation Needed]` 两个故意占位样例，以及不含标记的正常句子。
- 更新 `G1当前状态.md` 和 `scripts/README.md`。
- 用户运行 `check_todos.py` 验证通过：恰好报告原有 `TODO`、小写 `fixme`、混合大小写 `[Citation Needed]` 三项；普通句子未误报。状态 `WARN`，退出码 `1`。

## 2026-12-02

- 真实论文副本试跑：用户确认 `check_inputs.py` 检查无问题；具体 JSON 输出和退出码未贴出。
- 真实论文副本 `real-paper-pilot-ready` 用户试跑：`check_inputs.py` 输出 `PASS`、检查 4 个文件、退出码 `0`；`check_figures.py` 输出 `PASS`、检查 2 个文件、退出码 `0`。两脚本扫描范围不同，checked_files 不同属预期。
- 真实论文副本试跑：用户运行 `check_citations.py` 得到 `WARN`、29 项、退出码 `1`；其中 22 条 `CITE-002`（Bib 中未被正文识别为引用的条目），7 条 `CITE-004`（4 个 `@article` 缺 `journal` / `year`）。无 `CITE-001` 或 `CITE-003`。初步核对 `kang_model_nodate` 只在注释中出现，脚本忽略注释后报告未引用符合其规则；其余提示需结合作者意图判断。
- 真实论文引用结果说明：主文件使用 `\bibliography{acl2020}`；随包 `.bbl` 有 27 条已排版文献。`CITE-002` 报出的 22 条是 `.bib` 中未被正文引用的额外条目，不代表这 22 条应出现在已出版论文的文末列表。
- 真实论文副本试跑：用户运行 `check_references.py` 得到 5 条 `REF-002/WARN`（未被交叉引用的章节标签），无重复标签、未定义引用或前缀警告；退出码 `1`。这些章节标签未被引用不必然是论文错误。
- 真实论文副本试跑：用户运行 `check_figure_captions.py` 和 `check_table_captions.py` 均得到 `PASS`、检查 2 个文件、发现数 `0`，退出码均为 `0`。在该真实论文样本中，已扫描的图环境和表环境均检测到图题/表题；结果仅代表当前扫描范围和这篇样本。
- 真实论文副本试跑：用户运行 `check_todos.py` 得到 `WARN`，检查 4 个文件，共 19 条 `TODO-001`。提供的 19 条 evidence 均以 `%` 开头，位于 LaTeX 注释中；其中既有作者备注，也有 `Figure TODO` / `Table TODO` 占位字样。注释不会排版到论文正文，但当前脚本按设计会扫描注释，因此这些属于“源码命中”，不能直接视为发表版正文仍有 TODO。用户未提供此次退出码。
- 真实论文副本试跑：用户报告 `python compile.py notation` 退出码 `0`；随后 `check_symbols.py` 输出 `PASS`、检查 1 个文件、发现数 `0`，退出码 `0`。当前扫描范围未发现手写符号与已声明宏重复。
- 修复真实论文符号视图漏扫主文件：`compile.py notation` 现在将 `paper.tex` 的 `\\begin{document}` 至 `\\end{document}` 作为正文交给 math-mode 扫描，导言区仍用于宏定义映射而不当作正文；引入的正文文件仍单独扫描。`texscan.document_body()` 保留行号并剥除注释。更新 `paper-compile/scripts/README.md` 与 `paper-compile/references/notation.md` 说明范围。尚未运行测试，等待用户在 Git Bash 中生成视图并查看输出。
- 根据真实论文生成结果补充 notation 过滤：字体切换命令包住数字（如 `\\mathbf{13.5}`）时属于数字排版，不作为记号记录；更新机器视图头部，明确扫描 `paper.tex` 正文；空表文案改为“没有条目通过记号过滤”，避免误称没有数学内容。尚未运行测试。

## 2026-12-05

- 明确 G2 `numbers` 机器视图的第一版逻辑，设计草案见 `graduation/G2数字机器视图设计草案.md`。草案规定扫描入口正文及直接装配的 `.tex`、去除注释、保留数字原文与来源位置、分别记录 `6.2\\pm0.9` 中的两个数，并明确暂不识别文字数量词和宏展开数值。`numbers.md` 与正式契约尚未实现；本次未运行脚本或测试。
- G2 `numbers` 第一版已实现：新增 `core/numscan.py` 提取活动正文和直接引入文件里的数字字面量，新增 `views/numbers.py` 生成频率概览与逐处证据；`compile.py` 支持 `numbers` 视图，正式契约写入 `paper-compile/references/numbers.md`，同步更新 README 与 SKILL。仍只提取数字事实，不创建关系台账。尚未运行脚本或测试，等待用户在 Git Bash 中验证。
- 用户在真实论文副本生成 `numbers.md`，文件列出 `paper.tex`、`sentiment_table.tex`、`qqp_table.tex`、`bert_table.tex` 四个扫描来源，逐处清单约 280 条。用户研究表格 `paper.tex:1054` 的 `2.2`、`6.2`、`0.9` 均被提取，`6.2\\pm0.9` 分成两条并共享原文证据。发现明确排版噪声：`\\rotatebox{90}` 的角度与 `\\cmidrule{3-7}` 的栏位范围进入清单；模型名 `SST-2`、示例推文编号也成为候选数字。下一步先过滤确定的 LaTeX 排版参数，再由用户复跑；不把内容数字一概删除。用户未提供此次退出码。
- 根据真实论文输出，`core/numscan.py` 现在跳过 `\\rotatebox[...]{角度}` 和 `\\cmidrule(lr){列范围}` 中的排版参数；同时更新 `numbers` 视图的扫描限制说明和正式契约。源码中真正的实验数字仍按原规则提取。尚未运行脚本，等待用户复跑核对。
- 用户重新生成真实论文副本的 `numbers.md`（文件时间 2026-12-05 21:14，约 259 条逐处记录）。`paper.tex:657` 的 `\\cmidrule(lr){3-7}` 不再产生列号记录，`\\rotatebox` 角度不再出现在逐处清单；`paper.tex:1054` 的 `2.2`、`6.2`、`0.9` 等实验数字仍保留。排版参数过滤验证通过。模型名、示例推文编号等正文候选数字仍在，后续按使用目的再分类。用户未提供本次退出码。
- 开始设计 G2 `terminology` 机器视图，草案见 `graduation/G2术语机器视图设计草案.md`。第一版建议只统计显式 `\\kw{...}` 与作者声明的字面写法/命令，记录原始写法、次数、章节分布和来源证据；术语对应关系由作者声明，脚本不推断同义。尚未实现视图或运行测试。
- 实现 G2 `terminology` 第一版：新增 `core/termscan.py` 和 `views/terminology.py`，`compile.py terminology` 可生成术语使用清单；正式契约见 `paper-compile/references/terminology.md`。扫描 `paper.tex` 正文与直接引入的 `.tex`，统计 `\\kw{...}` 及作者声明的普通拼写和 LaTeX 命令，列出原始写法、次数、章节与源码证据，不自行推断同义或判断用词正确性。
- 在真实论文副本 `.copilot/config/terminology.json` 声明 `CheckList` 的字面写法与 `\\name` 命令对应关系，用于试跑；此关系根据该副本 `paper.tex` 中的宏定义人工确认，不是脚本自动推断。配置文件仅属于试跑副本。同步更新入口、说明和设计草案。尚未运行编译或测试，等待用户在 Git Bash 中生成并核对 `terminology.md`。
- 用户生成真实论文副本的 `terminology.md`：列出 4 个扫描源，`CheckList` 共 54 次，均为源码中的 `\\name` 调用；正文未见字面 `CheckList` 命中。核对发现章节标题 `\\section{\\name{}}` / `\\subsection{\\name{}ing ...}` 的嵌套花括号未被旧标题正则识别，导致部分使用被归到上一节。已改为按配对花括号读取标题，并更新契约；尚待用户重新生成视图验证章节归属。
- 用户重新生成 `terminology.md` 后核对通过：仍扫描 `paper.tex` 和 3 个直接引入的表格源文件，`CheckList` 总数仍为 54；`paper.tex:534`、`:538` 已归入 `\\name{}` 章节，`:937` 已归入 `\\name{}ing a Commercial System` 小节。摘要中位于首个章节标题前的使用标为 `(unassigned)`，符合当前按源码章节归属的规则。此次未由助手运行脚本；用户未提供退出码。
- 设计 G2 `labels` 机器视图，草案见 `graduation/G2标签机器视图设计草案.md`。按开题方案将源码中的标签/引用连接与 `.aux` 中的已解析编号/页码分开；当前真实论文与测试论文均无 `.aux`，首轮只能验证源码模式，不能声称已验证排版编号。仅写设计，未新增脚本、未运行编译或测试。
- 实现 G2 `labels` 第一版：新增 `core/labelscan.py` 提取活动正文与直接引入文件中的标签/引用，按逗号拆分引用目标；可选读取 `paper.aux` 和 `\\@input` 子 `.aux` 的 `\\newlabel` 编号、页码，并标示缺失、过期或部分读取状态。新增 `views/labels.py` 输出标签清单、引用连接和来源证据，接入 `compile.py labels`；正式契约见 `paper-compile/references/labels.md`。现有 G1 `check_references.py` 不变。未运行脚本或测试，待用户核对无 `.aux` 的源码模式；编号/页码模式仍未验证。
- 核对到新生成的 `labels.md` 位于 `real-paper-pilot-ready/.copilot/compiled/`，而非 `test-paper-prototype/.copilot/compiled/`；可能是 Git Bash 中 `PAPER_ROOT` 仍指向真实论文。真实论文视图列出 `paper.tex` 与 3 个直接引入表格源、14 个标签定义及其引用连接；`Aux status: missing`，编号/页码明确不可用。`sec:intro` 等 5 个未被引用章节标签与先前 G1 `REF-002` 结果相符。测试论文中的故意重复标签和缺失引用尚未通过新视图核对；`.aux` 解析也尚未验证。
- 用户生成测试论文的 `labels.md` 后核对通过：扫描入口 `paper.tex`、`sections/introduction.tex` 和 `sections/include-sample.tex`；`sec:intro` 两处定义分别列出，指向它的源码引用有 1 处；`sec:missing` 显示 `no source definition`，`fig:unused` 引用数为 0。注释中的 `comment-only-label`、`comment-missing-label` 未进入视图。`Aux status: missing` 且编号/页码明确不可用。此次只验证源码模式；未由助手运行脚本，用户未提供退出码；`.aux` 解析、过期和子辅助文件仍未验证。
- 为验证 `.aux` 模式，新增独立的 `graduation/labels-aux-pilot` 最小 LaTeX 测试论文：入口定义 `sec:intro`，通过 `\\include{sections/part}` 引入定义 `sec:part` 的子文件，并设置双向引用。预期用户亲自编译两次后产生 `paper.aux` 与 `sections/part.aux`，再运行 `compile.py labels` 核对编号、页码与子辅助文件读取。尚未编译或运行脚本；当前 PowerShell PATH 未找到 `pdflatex`，需用户在 Git Bash 中确认是否可用。
- 用户在 Git Bash 中确认 `command -v pdflatex` 无输出，执行 `pdflatex` 得到 `bash: pdflatex: command not found`；因此尚未产生真实编译的 `.aux`，这不是 `labels` 脚本错误。为继续验证解析器，新增独立且明确标为人工构造的 `graduation/labels-aux-parser-fixture`，含 `paper.aux`、`sections/part.aux`、`\\newlabel` 和 `\\@input` 正例，以及注释中的假键。仅能验证 `.aux` 解析逻辑，不能替代真实 LaTeX 编译。更新契约和视图说明：`current` 只表示文件时间戳不早于源码，不证明由 LaTeX 生成。尚未由助手运行脚本。
- 根据用户要求继续解决编译器缺失：确认常见 TeX 安装目录与 MiKTeX 注册表项原先均不存在；通过 Windows 软件源安装官方 `MiKTeX.MiKTeX` 25.12（当前用户范围），安装程序报告成功。已只读确认 `pdflatex.exe` 位于当前用户的 `AppData/Local/Programs/MiKTeX/miktex/bin/x64/`，该目录已加入用户级 PATH；原有终端需刷新 PATH 或新开 Git Bash。尚未由助手运行 `pdflatex` 或 `compile.py labels`，真实 `.aux` 验证仍待用户亲自编译。

## 2026-12-06

- 用户在 Git Bash 中临时补充 MiKTeX 的 PATH 后，`command -v pdflatex` 找到当前用户安装目录中的可执行文件；`pdflatex --version` 显示 MiKTeX-pdfTeX 4.23（MiKTeX 25.12），退出码 `0`。命令末尾提示尚未检查 MiKTeX 更新，但没有阻止版本查询。编译器可调用已验证；真正编译 `labels-aux-pilot` 并读取 LaTeX 生成的 `.aux` 仍待用户执行。
- 用户首次运行 `pdflatex -interaction=nonstopmode -halt-on-error paper.tex` 编译 `labels-aux-pilot`，退出码 `0`，得到 2 页 `paper.pdf`。首次出现 `sec:intro`、`sec:part` 引用未定义及“重新运行”的提示，属交叉引用首轮预期。已只读核对真实生成的 `paper.aux` 含 `\\newlabel{sec:intro}{{1}{1}...}` 和 `\\@input{sections/part.aux}`，子辅助文件含 `\\newlabel{sec:part}{{2}{2}...}`。尚待用户第二次编译消除引用警告，再生成 `labels.md` 验证解析结果。
- 用户第二次运行相同 `pdflatex` 命令，输出 2 页 PDF，退出码 `0`，日志不再出现 `sec:intro`、`sec:part` 引用未定义或“重新运行”提示；交叉引用编译已稳定。MiKTeX 仍提示尚未检查更新，但未阻止编译。下一步由用户运行 `compile.py labels`，核对视图能否从实际生成的主、子 `.aux` 读到编号与页码。
- 用户生成 `labels-aux-pilot/.copilot/compiled/labels.md` 后核对通过：视图显示 `Aux status: current`，同时列出真实编译生成的 `paper.aux`、`sections/part.aux`；`sec:intro` 显示编号 1／页 1，`sec:part` 显示编号 2／页 2，与两份 `.aux` 一致。两个标签的源码定义位置与双向 `\\ref` 连接也一致。至此，第一版的“无 `.aux` 源码模式”和“真实编译的主／子 `.aux` 解析模式”均已验证；过期或部分 `.aux` 的提示分支尚未单独验证。用户未提供本次 `compile.py labels` 的退出码，助手未运行脚本。
- 经用户确认，删除已冗余的人工 `.aux` 解析样例 `graduation/labels-aux-parser-fixture`；真实编译验证使用的 `graduation/labels-aux-pilot` 保留。删除前核对该目录仅有 5 个测试文件，且项目中仅开发日志提及它；历史记录保留以说明曾采用的验证思路。
- 设计 G2 `todos` 机器视图，草案见 `graduation/G2待办机器视图设计草案.md`。第一版计划复用现有 G1 `g1.json` 的 `todo_markers`、源码发现范围和字面匹配口径；视图额外记录注释／非注释类别、位置与原文，但不输出 G1 警告。实现时应将共同提取逻辑移入 `core/`，保持 `check_todos.py` 独立入口与既有退出码。本次仅写设计，未改脚本或运行测试。
- 实现 G2 `todos` 第一版：新增 `core/todoscan.py` 供 G1 `check_todos.py` 和 G2 共用标记配置、源码范围及首次字面命中逻辑；G1 保留原有 JSON、`TODO-001/WARN` 和退出码。新增 `views/todos.py`，按配置标记统计注释／非注释命中，列出原始写法、文件行号与证据；`compile.py` 接入 `todos`，正式契约见 `paper-compile/references/todos.md`。未运行脚本或测试，等待用户在 Git Bash 中对照 G1/G2 结果。
- 用户在测试论文运行 G1 `check_todos.py` 得到 `WARN`、检查 4 个文件、3 项 `TODO-001`，退出码 `1`；运行 G2 `compile.py todos` 成功生成 46 行视图，退出码 `0`。助手只读核对生成的 `todos.md`：三条命中的标记、实际大小写、文件与行号均与 G1 一致（`TODO` 第 4 行、`fixme` 第 72 行、`[Citation Needed]` 第 74 行），均归为注释；未命中的 `TBD` 计数为 0。测试论文的源码模式验证通过；真实论文副本的 G2 视图尚未试跑。
- 用户在真实论文副本生成 `todos.md` 后只读核对通过：扫描 `paper.tex` 与 3 个表格 `.tex`，配置的 `TODO` 命中 19 行，全部位于 `paper.tex` 的 LaTeX 注释；`FIXME`、`TBD`、`[citation needed]` 均为 0。19 条数量与此前 G1 真实论文试跑一致。视图仅说明源码含备注，不能推断已出版 PDF 正文存在 TODO。用户未提供本次退出码，助手未运行脚本。
- 转向 G2 `patterns` 机器视图，设计草案见 `graduation/G2行文机器视图设计草案.md`。开题方案仅要求句首频率与行长分布；草案将“句首候选”限定为可识别正文段落，将“行长”明确为去注释后的 `.tex` 源码字符数，分别列出噪声边界、证据和非判定性质。尚未实现脚本或正式契约，本次未运行测试。
- 实现 G2 `patterns` 第一版：新增 `core/patternscan.py` 近似提取活动正文的英语句首词／中文句首首字，并统计去注释后的非空 `.tex` 源码行长；`views/patterns.py` 输出频率、逐处证据、长度区间和最长行。接入 `compile.py patterns`，正式契约见 `paper-compile/references/patterns.md`。新增独立 `graduation/patterns-pilot`，含重复句首、跨行、小数、缩写、中文、注释、图题和长源码行等故意测试样例。尚未运行脚本或测试，等待用户亲自生成视图后核对。
- 用户生成 `patterns-pilot/.copilot/compiled/patterns.md` 后，助手只读对照源码核对：扫描入口和直接引入文件；英语句首 `we` 7 次、中文首字 `本` 2 次，跨行句子与格式命令内容有记录；`e.g.` 和 `3.14` 未导致额外句首；未知宏开头跳过 1 次，注释和图题未进入句首统计。行长统计为 12 条非空活动源码行，最长 `sections/example.tex:13` 为 157 字符，与故意长行一致。独立样例的输出核对通过；用户未提供本次退出码，助手未运行脚本。下一步检查真实论文副本的噪声。
- 用户生成真实论文副本的 `patterns.md` 后，助手只读核对：扫描 `paper.tex` 和 3 个直接引入的表格源文件；行长部分为 475 条非空活动源码行，中位数 72、最大 655 字符，表格行进入源码行长统计符合设计。句首部分存在明确噪声：从 `sentiment_table.tex`、`qqp_table.tex`、`bert_table.tex` 的表格单元格抽出 19 条候选，包括 `goes`、`matthew`、`isabella` 等；这些文件在 `paper.tex` 的表格环境中引入，当前扫描子文件时未继承环境状态。正文中的例句宏、脚注和缩写也产生少量可见候选，例如 `paper.tex:862` 的 `template`、`:1212` 的 `n`。另有 108 个未展开宏开头候选被跳过；这个数字不是“漏掉 108 个真实句子”。下一步先修复跨文件表格边界，保留表格源码行长，再由用户复跑；其它噪声继续按通用规则评估。用户未提供本次退出码，助手未运行脚本。
- 修复 `patterns` 的直接引入文件环境边界：`core/patternscan.py` 按 `paper.tex` 中命令出现顺序记录 `\begin`、`\end` 与 `\input`／`\include`，将引入位置是否属于图、表、数学等排除环境传给子文件的句首扫描；同一子文件若也在普通正文引入，仍只分析一次。所有直接引入文件的非空活动源码行仍进入行长统计。独立 `patterns-pilot` 增加表格内引入的故意测试子文件 `sections/table_rows.tex`，其 `Tableonly` 句首应被排除，源码行应计入行长。已更新正式契约和视图说明；尚未运行脚本或测试，等待用户在 Git Bash 中复跑小样例与真实论文副本。
- 用户重新生成两份 `patterns.md` 后，助手只读核对通过：独立样例扫描入口、正文子文件及表格子文件；`we` 仍 7 次、中文首字 `本` 仍 2 次、宏开头跳过 1 次，`Tableonly` 未进入句首清单，`sections/table_rows.tex:1` 的 66 字符行进入行长统计（总活动行 18）。真实论文的句首逐处清单现为 176 条，全部定位到 `paper.tex`；此前表格子文件贡献的 19 条候选消失。三个表格文件仍列为来源，源码行长仍为 475 行、中位 72、最长 655 字符。宏开头候选从 108 降至 13，说明此前大量跳过项也来自表格。正文的例句宏与缩写仍有可见噪声，例如 `template`、`n`；下一步评估通用处理边界。用户未提供本次退出码，助手未运行脚本。
- 为减少正文例句与脚注造成的句首误报，`core/patternscan.py` 在句首扫描前忽略非格式命令花括号参数内的 `.?!。！？`，用配对花括号处理嵌套或跨行参数；`\emph`、`\textbf` 等简单格式命令仍保留内部句界。这是对所有同类命令的通用近似规则，不依赖真实论文的命令名；代价是自定义命令若包着真正的正文，内部句子可能漏计。测试论文增加故意的例句宏与跨行脚注反例，正常 `We` 句首应保留。正式契约与视图限制已更新；`No.` 等缩写另作后续边界。尚未由助手运行脚本或测试，等待用户亲自复跑两份论文。
- 用户重新生成两份 `patterns.md` 后，助手只读核对：小样例的 `we` 为 11 次、中文首字 `本` 为 2 次，例句宏和跨行脚注内部的 `First`、`Second`、`Inside`、`Another` 均未成为句首；正常正文及 `\emph{We}` 的句首仍在，21 条活动源码行、最长 157 字符。真实论文逐处句首从 176 减至 165 条，全部位于 `paper.tex`；`we` 保持 28 次，`template`、`yields` 等例句噪声不再出现在频率表，行长仍为 475 行、中位 72、最长 655 字符。`paper.tex:1212` 的 `No.` 后仍有假候选 `n`，留作下一条边界处理。用户未提供本次退出码，助手未运行脚本。
- 为消除 `No.` 编号缩写产生的假句界，`core/patternscan.py` 仅在 `No.` 后的下一个词以数字开头、或由字母后接数字时保护句点；`No. We ...` 仍按真正句末处理。独立测试论文增加故意的 `Record No. N12345 ...` 反例和 `No. We disagree.` 正例，正式契约与视图限制同步说明条件及剩余近似性。尚未运行脚本或测试，等待用户亲自复跑两份论文。
- 用户重新生成两份 `patterns.md` 后只读核对通过：小样例的 `we` 为 13 次、中文首字 `本` 为 2 次、`record` 与 `no` 各 1 次，`No. N12345` 未产生假句首 `n`，`No. We disagree.` 仍产生 `no` 和 `we` 两项；活动源码行 23 条。真实论文的假句首 `n` 消失，逐处句首从 165 减至 164 条，全部位于 `paper.tex`，`we` 仍为 28 次；行长仍为 475 行、中位 72、最长 655 字符。仍有可解释的近似误差，如 `paper.tex:1106` 的 `\citet{...} note ...` 在源码扫描中将 `note` 视为开头，因为作者名由引用命令生成。第一版 `patterns` 作为带证据的近似机器视图暂时收尾，不宣称精确句法分析；下一步转向 G2 策展台账设计。用户未提供本次退出码，助手未运行脚本。
- 开始 G2 `claims` 策展台账设计，草案见 `graduation/G2论断台账设计草案.md`。对照开题方案与师兄仓库的“判断归作者、机器视图可重建、台账只初始化一次且不覆盖、正式契约随产物落地”约定，拟定重要论断的收录范围、原文与来源、四种状态、证据、作者确认以及修改治理。建议台账暂放目标论文的 `.copilot/ledgers/claims.md`，明确这是待定设计路径；目前仅写草案，未创建台账、契约或脚本，未运行测试。下一步先用虚构小样例手工核对字段，再决定最小实现。

## 2026-12-10

- 对照七种 G2 机器视图的注释和装配范围，发现 file_map 所用的 core/texscan.py 装配顺序读取了 paper.tex 原始行，注释中的 input/include 可能被当作有效引入；显式带 .tex 后缀的输入也无法匹配。现已在匹配前去掉 LaTeX 注释，逐个读取同一行的引入命令，并兼容带或不带 .tex 后缀的目标。
- test-paper-prototype 新增两个明确标为故意边界样例的现有文件：commented-only.tex 只被注释中的 input 提及，应在 file_map 中标为未引入；explicit-suffix.tex 由活动的 input{sections/explicit-suffix.tex} 引入，应标为已引入。未由助手运行测试；等待用户在 Git Bash 中重新生成 file_map 核对。
- 用户重新生成测试论文的 file_map.md（文件时间 2026-12-10 20:26），助手只读核对：sections/explicit-suffix.tex 显示为已引入；sections/commented-only.tex 虽存在且在注释中被提及，显示为未引入；原有 commands.tex、introduction.tex、include-sample.tex 仍列出。两个新边界样例的生成结果符合预期；用户未提供此次 compile.py 的退出码，助手未运行脚本。
- 修正 file_map 的 In paper.tex 列：core/texscan.py 在装配顺序中保留原始 input/include 命令类型，views/file_map.py 据此显示实际命令；未引入文件仍标记 not included yet。同步更新 references/file_map.md。测试论文已有活动 include、活动 input（含显式 .tex 后缀）和注释 input 样例；尚未由助手运行脚本，等待用户重新生成视图核对。
- 用户重新生成 file_map.md（文件时间 2026-12-10 20:33），助手只读核对：sections/include-sample.tex 显示原始命令 include；sections/explicit-suffix.tex 显示 input；sections/commented-only.tex 仍显示未引入。命令类型显示修复在现有样例中符合预期。用户未提供本次退出码，助手未运行脚本。
- 修正 patterns 的作者式引用句首边界：core/patternscan.py 将 citet、citealt、citealp、textcite、citeauthor 命令调用保留为未展开宏占位，避免把引用命令后的源码词（真实论文 paper.tex:1106 的 note）误报为句首；同一句之后的真正新句仍可统计。patterns-pilot 增加两条故意的引用句首样例，references/patterns.md 与视图限制同步说明。尚未由助手运行脚本或测试，等待用户在 Git Bash 中重新生成独立样例和真实论文视图。
- 用户重新生成 patterns-pilot 与真实论文的 patterns.md 后，助手只读核对：小样例的 note、report 未成为句首，两个引用句后的 We 仍记录在 sections/example.tex:19、:20；we 从 13 增至 15，未展开宏开头从 1 增至 3，活动源码行从 23 增至 25。真实论文 paper.tex:1106 的假句首 note 消失；we 仍 28 次，未展开宏开头从 13 增至 14，活动源码行仍 475。此边界样例符合预期；用户未提供两次 compile.py 的退出码，助手未运行脚本。
- 修复单文件论文边界：compile.py 不再要求 paper.tex 之外必须有额外 .tex 或独立正文文件；notation 继续以 paper.tex 正文为一个扫描来源，file_map 在无额外 .tex 时给出明确说明。新增 graduation/single-file-pilot（仅 paper.tex 和说明），含导言区 Dataset 宏与正文一次数学使用，作为故意的单文件正例。同步更新 file_map 契约。助手未运行脚本或测试，待用户在 Git Bash 中生成 file_map 与 notation 核对。
- 用户生成 single-file-pilot 的 file_map.md 与 notation.md（同一时间 2026-12-10 20:46），助手只读核对：file_map 明确说明没有额外 .tex 文件；notation 列出数学记号 mathcal{D} 由宏 Dataset 生成、使用 1 次、首次位置 paper。单文件边界的生成结果符合预期。更正此前口头预期：非空 notation 表不直接显示扫描来源数；代码实际扫描 paper.tex 一个正文来源。已修正样例 README。用户未提供 compile.py 退出码，助手未运行脚本。
- 复核 G2 claims 台账设计草案：区分 candidate 与 author-confirmed，增加 confirmed_by、confirmed_on 两个作者确认字段；未核实依据的候选先用 placeholder，并在 support 写明缺少什么及核实责任，AI 对可能状态的建议只写 note。built/proven/planned 分别需要可核对的实现、效果证据或计划来源；作者可确认占位状态，但不得把它冒充已实现。虚构记录和修改治理流程已同步更新。此次只改设计草案，尚未创建正式台账、契约或脚本，也未运行测试。

## 2026-12-13

- 用三条完全虚构的论文论断手工核对 G2 claims 草案字段：实验数字从 candidate/placeholder 到模拟作者确认的 proven；已实现能力对应 built；未来计划对应 planned。示例明确标明论文、证据、确认人和日期均为演示内容，不代表真实项目进展或用户确认。现有字段足以表达这三类论断及确认过程，但不能自动证明证据真实，也不负责跨节数字相等关系。只修改 graduation/G2论断台账设计草案.md 与本日志；未创建正式台账、格式契约或脚本，助手未运行测试。
- 核对仓库现有约定后，在 G2 claims 草案中选定目标论文侧 `$PAPER_ROOT/.copilot/ledgers/claims.md` 作为第一版建议路径，并补充 Markdown 记录模板、相对路径口径、稳定编号、候选与确认字段的填写方式，以及原文变化后的待复核要求。仓库原说明只要求台账位于 `.copilot/` 并持久保存，`ledgers/` 是本设计新增的具体子目录；目前未创建正式台账、格式契约或初始化脚本，也未运行测试。
- 补齐 G2 claims 草案的旧确认过期边界：`review` 增加 `needs-review`，用于曾经确认、但论文原句或依据已变化且尚未重新核对的记录；保留原文、依据和上次确认人/日期作为历史线索，`status` 此时不能当作当前论文的有效结论。虚构的 75% 改为 78% 例子展示工具只提示差异、作者决定是否重审和如何修订。只改设计草案与日志，未创建正式台账或脚本，助手未运行测试。
- 在 test-paper-prototype/.copilot/ledgers/claims.md 建立不含任何论断记录的空台账，同时新增 paper-compile/references/claims.md 格式契约，说明字段、候选/已确认/待复核状态、持久保存和作者负责的边界。更新 references 索引、仓库/skill 状态说明及 G2 草案，明确这只是空样例与契约，尚未筛选真实论断或实现自动维护。测试论文目录不是 Git 仓库，故暂不能验证论文侧版本追踪；未创建初始化脚本，助手未运行测试。
- 在 test-paper-prototype/sections/introduction.tex:2 的现有评估句末追加注释，明确它是故意虚构的 G2 候选样例，不移动既有行号；手工在 .copilot/ledgers/claims.md 登记 CLM-001，保留原句、位置、缺少的方法/数据/结果证据，状态为 placeholder、review 为 candidate，作者确认字段留空。同步更新 claims 契约、仓库状态说明和草案；这不代表真实实验结果或已获作者确认。助手未运行脚本或测试。
- 新建 graduation/G2依赖台账设计草案.md，仅用完全虚构的 ToySet 准确率样例讨论摘要、实验表格和结论的数字同步关系。草案区分 numbers.md 的数字提取、作者确认“是否同一结果”的判断、以及确认关系后可能进行的数值比较；建议记录关系 ID、含义、三个位置及原文、比较条件和作者确认状态。强调台账保存持久关系而非当前 PASS/FAIL，数字不同应先定位并由作者核对原因。未创建正式 dependencies 台账、格式契约或检查脚本，助手未运行测试。
- 继续细化 dependencies 草案：将“作者确认三处是否指同一结果”与“在已确认关系下核对当前数值”拆成两个步骤；列出同数值但不同指标、关系尚未确认、确认后数值不同、以及宏值无法提取四种边界。当前一致只说明这些位置的写法相符，不证明实验真实；本次比较结果不作为持久台账状态。仍未创建正式台账或比较脚本，助手未运行测试。
- 新建独立的 graduation/dependencies-numbers-pilot：paper.tex 摘要、直接引入的 sections/results.tex 表格和 sections/conclusion.tex 结论各写一个完全虚构的 `75\%`，另有 README 给出 Git Bash 运行命令和预计三个源码位置。此样例只验证现有 numbers 视图能否列出三处字面量；它不创建 dependencies 台账，也不判断数字关系。助手仅静态核对文件与行号，未运行编译器或测试，等待用户亲自生成视图。
- 用户生成 dependencies-numbers-pilot/.copilot/compiled/numbers.md 后，助手只读核对：扫描来源为 paper.tex、sections/results.tex、sections/conclusion.tex；`75\%` 计 3 次，位置分别是 paper.tex:5、sections/results.tex:8、sections/conclusion.tex:2，与源码一致。这只验证数字字面量提取及定位，不证明三个数字语义上属于同一实验，也不构成 dependencies 一致性判定。用户未提供本次 compile.py 的终端退出码；助手未运行脚本。
- 在 dependencies-numbers-pilot/.copilot/ledgers/dependencies.md 手工登记 DEP-001：列出摘要、表格、结论的真实样例路径与原文，写明“若确属同一实验和指标，则数值及单位应相等”，review 保持 candidate、确认字段留空。新增 paper-compile/references/dependencies.md 格式契约，并同步索引、仓库状态说明、样例 README 和设计草案。数字视图已能定位三个字面量，但依赖关系尚未获作者确认，也没有比较脚本或 PASS/FAIL；助手未运行测试。
- 复核 DEP-001 的比较前提：在 meaning/relation 中补明同一方法版本、实验运行、ToySet 数据集和 accuracy 指标；样例缺方法版本及运行标识，故保持 candidate。设计草案与格式契约明确候选/待复核跳过正式比较、已确认但原文变化时报告漂移、数字或单位无法唯一提取时报告无法核对。原文里的 75% 变成 78% 会让旧摘录过期，不能仅凭旧确认给出正式 PASS/FAIL；作者需先复核关系。只修改台账与说明文档，未写比较脚本，助手未运行测试。
- 新增独立 G2 只读脚本 paper-compile/scripts/check_dependency_sources.py：解析 dependencies 台账的 DEP 记录和 members，逐项核对论文根目录内的 .tex 文件、行号与原始源码行（去首尾空白后）是否和登记摘录一致。JSON 明示 `relationship_checked: false`；匹配为 PASS/0，来源缺失或变更为 WARN/1，根目录、台账、格式或读取错误为 ERROR/2。同步脚本 README、台账契约、样例 README 和设计草案。此检查不确认候选关系、不比较数字、不修改台账；助手未运行脚本或测试，等待用户在 Git Bash 中验证。
- 用户在 Git Bash 中运行 check_dependency_sources.py，输出 PASS、scope 为 source anchors only、relationship_checked 为 false、record_count 1、checked_members 3、finding_count 0，随后确认退出码 0。说明虚构样例的三个台账原文锚点目前与 .tex 源码一致；不代表作者确认三处属于同一实验，也不代表数字一致性审查已实现。助手没有代跑测试。用户追问为何新增脚本，需明确它只是可选的台账过期提示辅助能力，非开题方案强制要求。
- 为让虚构依赖关系的条件更直观，在 dependencies-numbers-pilot 的摘要、结果表和结论同一原有行分别写入 Method A、ToySet、Run Alpha，保留三个 `75\%` 和原行号；同步修改 DEP-001 的原文摘录、meaning、note，review 仍为 candidate，确认字段仍为空。README 和 G2 dependencies 草案已说明旧 numbers.md 的证据片段需要用户重生成；相同实验标签不证明实验真实，也不等于作者已确认关系。助手未运行脚本或测试。
- 用户在 Git Bash 中重新运行 compile.py numbers 与 check_dependency_sources.py，两个退出码均为 0；后者输出 PASS、record_count 1、checked_members 3、finding_count 0、relationship_checked false。助手只读核对新 numbers.md：仍扫描三个文件，`75\%` 计 3 次，三个出现位置不变，证据片段均包含 Method A、ToySet、Run Alpha。仅验证数字库存和台账原文定位；DEP-001 仍为 candidate，尚无作者确认或数值一致性判定。助手未代跑脚本。
- 在 G2 dependencies 设计草案中加入完全虚构的“作者已确认关系”纸面模拟，区分三处 75% 相符、台账与源码同为 75/75/78 时疑似不一致、只有源码改动时台账摘录过期、以及目标数字无法读取四类报告。明确这是未来数值核对的报告设计，不是已有脚本输出，也不是用户对论文或样例的实际确认；pilot 中 DEP-001 保持 candidate。同步更新草案中的实际验证状态，助手未运行脚本或测试。
- 新增独立 G2 数值脚本 paper-compile/scripts/check_dependency_numbers.py：复用依赖台账与源码锚点读取、使用 numbers 视图同一数值提取器；仅对 `review: author-confirmed` 且 `relation_type: equal_numeric`、原文仍匹配的记录比较唯一数值和相同单位。候选/待复核跳过，源码变更报告 STALE，值缺失或含糊报告 UNAVAILABLE，不支持的关系类型报告 UNSUPPORTED；不更新台账或判断实验真伪。新建完全虚构的 dependencies-confirmed-pilot：`DEMO-AUTHOR` 是虚构确认人，摘要/表格 75%、结论 78% 是故意不一致样例；原有 dependencies-numbers-pilot 仍为 candidate。同步契约、脚本说明、样例 README 和 G2 草案。助手只静态检查文件，未运行脚本或测试，待用户在 Git Bash 验证。
- 用户在 Git Bash 中亲自验证 check_dependency_numbers.py：原候选样例输出 SKIP、DEP-001 为 SKIPPED、compared_count 0、退出码 0；完全虚构的模拟确认样例输出 WARN、DEP-001 为 MISMATCH、compared_count 1，摘要/表格/结论分别为 75%、75%、78%，退出码 1。两条已验证路径符合预期；这是人工构造样例，不代表真实实验有错。助手未代跑测试。MATCH、STALE、UNAVAILABLE 等路径仍未由用户验证。
- 为验证数字比较脚本的 MATCH 分支，新建完全虚构的 graduation/dependencies-matched-pilot，摘要、表格、结论均写 Method A / ToySet / Run Alpha 的 75%，台账由虚构的 DEMO-AUTHOR 模拟确认且三个原文锚点与源码一致。保留原 75/75/78 反例，不改比较脚本。新增 README 给出 Git Bash 命令和预期 PASS、MATCH、compared_count 1、退出码 0；助手只静态核对文件与行号，未运行测试，等待用户亲自验证。
- 用户在 Git Bash 中亲自运行 dependencies-matched-pilot 的 check_dependency_numbers.py，输出 PASS、record_count 1、compared_count 1、DEP-001 为 MATCH，摘要/表格/结论均为 75%，三个源码位置正确，退出码 0。至此候选 SKIP、故意不一致 MISMATCH、模拟一致 MATCH 三条核心路径均已由用户验证；这仍是完全虚构的实验与确认，不证明真实论文结果。STALE、UNAVAILABLE 等边界尚未验证，助手未代跑测试。

## 2026-12-15

- 开始本周真实论文副本只读观察，记录见 graduation/G2真实论文候选关系观察.md。发现 paper.tex:282（摘要）与 :497（引言）有相近的用户研究倍数概括；表格 :1049、:1054 中 Unaided 与 Cap.+templ. 的均值分别为 5.8/13.5、2.2/6.2，若确属同一比较，比例约 2.33 与 2.82。仍需核对摘要“使用工具”对应哪一实验组、表格指标及措辞精度；不认定已发表论文有错误，也未创建已确认台账行。现有 numbers 视图只提取表格数字字面量，不能理解 twice/almost three times 或自动算倍数，equal_numeric 脚本不适用。助手未修改论文副本，未运行脚本或测试。

## 2026-12-16

- 继续只读核对真实论文的用户研究分组和倍数概括，并补充 graduation/G2真实论文候选关系观察.md。paper.tex:1026–1028 定义 Unaided、Cap.only、Cap.+templ. 三组；表格 :1049/:1054 的均值表明 Cap.+templ. 对 Unaided 的测试数与问题数比例约为 2.33、2.82，较贴近摘要 :282 与引言 :497 的概括。Cap.only 对 Unaided 的比例约为 1.76、2.5；正文 :1087 又把两个 CheckList 组一起称作使用工具的用户，因此具体组别映射仍需人工核实。当前只记录候选观察，不认定论文有错，不将 claims 状态设为 proven，也未修改论文或运行测试。
- 在 real-paper-pilot-ready/.copilot/ledgers/claims.md 手工登记 CLM-001，保留已发表论文副本 paper.tex:282 的摘要原句、表格 :1044–1054 的候选证据及比较组别疑问。status 为 placeholder、review 为 candidate，确认人和日期留空；这表示证据解释尚待人工核对，不是论文错误报告，也不是论文作者确认。同步修正 G2 观察文档中的台账状态描述。未修改论文源码，助手未运行脚本或测试。
- 新增 graduation/G2表格比例与文字概括关系设计.md，梳理真实论文用户研究表的三组均值、两种主要候选比较口径（完整工具组对未辅助组，以及两个工具组的近似合并对未辅助组）、倍数算法与人工判断边界。合并值仅据人数相等和表内已舍入均值粗算，不代表论文正式统计。说明现有 equal_numeric 只比较直接相等的数字，未来如需支持比例概括须先确认组别和指标，再考虑通用关系类型；目前未建 dependencies 行、未改脚本或论文、未运行测试。
- 在真实论文副本中找到更直接的相等数值候选并记录于 graduation/G2真实论文数值相等候选观察.md：paper.tex:850 写 Amazon 对随机 URL/账号变化测试的 24.8\%，sentiment_table.tex:15 的对应行、Amazon 列为 24.8，百分比单位来自 paper.tex:654–664 的表头。候选关系在语义上合理，但当前 equal_numeric 脚本要求目标行只有一个数值且单位直接可比；表格行有五个模型数字，单位在表头，故不能直接据此输出 MATCH。未建立或确认正式 dependency，未改论文/脚本，助手未运行测试。
- 在同一观察文档中补充表格单元格定位草案：分别锚定表格装配、测试行、Amazon 列及表头百分比单位，再选中唯一目标值；行/列表头变动、目标不唯一或表格结构无法可靠解析时交给人工复核。特别指出表格例句含其他数字，不能从整行数字顺序猜单元格。此为未来通用能力的设计讨论，尚未改 dependencies 契约、台账或脚本，助手未运行测试。
- 汇总两个真实论文 G2 试用场景于 graduation/G2真实论文试用小结与下一步优先级.md：机器视图可定位数字，claims 候选可保存摘要论断及疑问；当前数字比较器无法处理表格多列单元格或“约两倍”语义。建议下一项先做通用的 claims 原句定位与变更提醒，范围为单行源码锚点、只读报告漂移，不自动改台账或确认论断；表格定位和比例概括暂留设计阶段。本次仅更新文档，助手未运行测试。
- 新增独立 G2 只读脚本 paper-compile/scripts/check_claim_sources.py，逐条核对 claims 台账的单行 verbatim 原句是否仍位于登记的相对 .tex 文件与行号；JSON 明示 evidence_checked false，匹配 PASS/0，漂移 WARN/1，输入错误 ERROR/2。测试论文台账 CLM-001 去掉原句外层展示引号以符合源码原文，新增明确标记故意过期、完全虚构的 CLM-002 作为反例。同步脚本说明、claims 契约、仓库说明和阶段小结；脚本不修改台账或确认论断。助手只静态核对，未运行脚本或测试，等待用户在 Git Bash 验证。
- 用户在 Git Bash 中亲自验证 check_claim_sources.py：测试论文报告 WARN，record_count/checked_claims 均为 2，仅故意过期的 CLM-002 触发 CLM-SOURCE-001，退出码 1；真实论文副本报告 PASS，检查 1 条、finding_count 0，退出码 0。两次均为 evidence_checked false，只证明登记原句的位置匹配情况，不证明论断或实验结果。助手未代跑测试；缺文件、错误输入、跨行原句等边界尚未验证。
- 新建 graduation/G2第一版人工审查流程.md，将“读源码与机器视图→手工/LLM 提议 claims 或 dependencies→作者核实→来源检查→适用时的已确认数字比较→变更后复核”串成当前可操作流程。分别用真实论文候选 CLM-001 和完全虚构的 ToySet 依赖样例说明边界，标明三个 G2 辅助脚本及已由用户验证的结果，也列出尚未实现的自动挑选、作者审核、复杂表格与倍数语义能力。本次仅修改文档，助手未运行测试。
- 新建 graduation/G2_LLM提议与作者审核演示.md，由本次对话中的 LLM 实际为虚构测试论文 CLM-001 和已发表论文试跑副本 CLM-001 写两份审核建议，逐项保留原句、可定位证据、解释、缺口和建议处置，并把作者决定留空。区分“本次助手手工参与”与“项目尚未接入自动 LLM 调用”；不伪造实验或作者确认，不修改已有台账状态。同步在人工审查流程文档中链接该演示；本次仅更新文档，助手未运行测试。
- 按仓库一目录一 Skill、paper-compile 保持机械层的约定，新增上层 paper-review/SKILL.md 及 references/proposal.md：由宿主 Agent 的模型读取相关机器视图和源码，一轮提出 1–3 条可溯源的 claim/dependency 候选，注明证据与不确定性，等待作者决定后才可维护持久台账；无模型 API 密钥或自动确认。纠正先前“写入 paper-compile”建议，并保留 graduation/G2_LLM提议与作者审核演示.md 作为创建 Skill 前的手工案例。随后在当前 Agent 会话手工加载新 Skill，针对完全虚构的测试论文复核已有 CLM-001，输出 1 条带原句、出处、证据缺口和待作者决定的建议，见 graduation/G2_paper-review首轮试跑.md；未重复登记、未确认，也未把故意过期的 CLM-002 误当研究结果。宿主自动发现/安装及外部 API 未验证。助手未运行编译器或检查脚本。

## 2026-12-19

- 为在无法使用 Claude Code 时试用 Qwen Code，核对 Qwen Code 官方 Agent Skills 与配置说明：现有 paper-review/SKILL.md 的名称、描述和目录结构符合其基本格式；Qwen Code 可通过项目 `.qwen/settings.json` 的 `skills.directories` 扫描本仓库。仓库 README 新增 Qwen Code 接入说明，虚构测试论文新增仅指向本机 Skill 仓库的 `.qwen/settings.json`，不含 API Key；未改论文源码、台账或检查脚本。本机未发现 `qwen` 命令，宿主实际发现和审查流程尚待用户安装后亲自验证；助手未运行测试。

## 2026-12-20

- 用户在 Windows PowerShell 中启动 Qwen Code 0.30.6，使用本人阿里云百炼 Standard API Key 完成交互式认证，并将审批模式改为“请求授权”；API Key 未写入项目仓库或发给助手。用户从虚构测试论文目录运行 `/skills`，截图显示 `paper-compile`、`paper-review` 均已被 Qwen Code 发现且启用，验证了项目 `.qwen/settings.json` 的宿主发现路径。同步更新仓库 README 的验证状态；尚未在 Qwen Code 中调用 `paper-review` 审查论文，也未验证其实际提议质量、台账保护或外部 API 自动调用。助手未运行脚本或测试，未改论文或台账。
- 用户在 Qwen Code 中调用 `/paper-review`，按明确的只读指令复核完全虚构的测试论文 CLM-001。截图显示模型读取了 claims 台账、file_map 视图及 Skill 的 proposal 格式，输出原句 `sections/introduction.tex:2`、候选状态、缺少实验依据、建议动作和待作者决定，并排除了故意过期的 CLM-002；没有显示写文件或运行脚本。助手静态对照源码发现一处明确错误：输出称 `paper.tex:10` 引入引言，实际 `\input{sections/introduction}` 位于 `paper.tex:7`；“全文无方法/结果”等绝对化措辞也未由截图中的读取轨迹充分证明，应限定为已检查范围。因此记为首轮行为部分验证，不能宣称全部引文位置准确或系统已完成语义审查。更新 README 的状态描述；未改 Skill、论文或台账，助手未运行测试。
- 针对首轮 Qwen 审查的两项具体问题，收紧 `paper-review/SKILL.md` 和 `references/proposal.md`：提议中所有 `.tex` 位置（包括装配命令和旁证）必须以当前源码复核，无法确认的行号不得猜测；“未找到证据”须列出实际检查的已装配文件或章节，只有覆盖全部已装配源码才可说全文缺失。该修改只调整 Agent 的审查说明，不改 G1/G2 脚本、论文或持久台账；Qwen Code 是否遵守新说明待用户重启宿主后亲自复核，助手未运行测试。
- 用户重启 Qwen Code 并按含明确核对要求的新提示词复核虚构 CLM-001。所提供的报告上半段列出已检查文件，将主文件引言装配位置报为 `paper.tex:7`、论断原句报为 `sections/introduction.tex:2`，均由助手静态对照当前源码确认；缺少依据的判断限定为已检查源文件，并把未组装的 `commented-only.tex` 排除在 assembled scope 外。当前 claims 台账仍为 `review: candidate`，确认字段为空。截图未覆盖报告后半段，因此整体提议质量、最终作者决定措辞和是否还有其他错误暂未核实；本次提示词也显式要求核对行号与范围，不能单独归因于 Skill 文本修改。同步更新 README 的阶段状态；助手未运行测试，未改论文或台账。
- 用户补充第二轮报告下半段截图：Qwen 将“缺少方法描述、数据集记录、实验设置和评估结果”的判断限定在已检查源文件内；结论确认 CLM-001 原句位置与装配关系，并建议保持 `review: candidate`、不修改台账；故意过期的 CLM-002 被跳过。助手再次静态读取 claims 台账，确认 CLM-001 仍为 candidate，`confirmed_by`、`confirmed_on` 为空。报告没有单列“作者决定：待定”，这是提议格式尚未完全遵守的一处小缺口；也没有证据表明本轮运行了来源检查脚本。截图末尾显示 Qwen Code “Updated 2 memories”，这是宿主的记忆提示，具体内容和保存位置未检查，不能当作台账修改或作者确认。本轮新证据补全了第二次只读试跑的结论，但提示词同时明确要求核对行号与范围，不能将改进单独归因于 Skill 修改；助手未运行脚本或测试，未改论文或台账。
- 用户通过 `/memory` 查看 Qwen Code 记忆菜单，选项目记忆时出现 `spawn explorer ENOENT`，表示宿主未能启动资源管理器，不能据此推断记忆内容有误。助手在用户截图所示的本机路径只读核对：用户记忆记录其为开发论文审查系统的大四学生；项目记忆明确写明 test-paper-prototype 完全虚构、CLM-001 仅为无评估证据的 candidate、CLM-002 为故意过期的测试记录，两者都不是真实研究结果，并提醒不得未经作者确认升级为 proven。两条记忆没有把候选误记为作者已确认或真实成果。未改 Qwen 记忆、论文、台账、配置或脚本，未运行测试。
- 用户在当前 Qwen Code 会话中对完全虚构的 `dependencies-numbers-pilot` 的 DEP-001 执行 `/paper-review` 只读复核。截图显示模型逐一核对 `paper.tex:5`、`sections/results.tex:8`、`sections/conclusion.tex:2` 及 `paper.tex:7-8` 的装配关系，区分“三处字面量同为 `75\%`”与“作者确认它们应保持相等”，保留 `review: candidate`，作者决定写为“待定”，未宣称正式 MATCH 或真实实验。助手静态对照当前源码、机器视图和台账确认上述位置及候选字段。发现一处报告出处错误：Qwen 称 `numbers.md` 的 note 说视图待刷新；这句话实际上来自持久台账的 `note`（样例 README 也保留了旧说明），当前 `numbers.md` 已显示三处更新后的 Method A / ToySet / Run Alpha 原文。因而本轮语义边界基本正确，但不能称全部证据归属准确；旧台账备注和 README 也需要后续核实清理。未改台账或论文，助手未运行编译器或检查脚本。
- 清理虚构 `dependencies-numbers-pilot` 样例中的过时说明：README 改为描述当前 `numbers.md` 已记录三处更新后的原文，并提醒将来修改源码后再生成；还纠正了“尚无数字一致性检查器”为“现有检查器会跳过未确认的 candidate”。DEP-001 的 `note` 同步去掉“现在必须刷新”的旧提示。未改关系条件、成员原文、`relation_type`、`review: candidate` 或空白的作者确认字段；没有重新生成视图或运行脚本。该样例目录不是 Git 仓库，现有文件均原地保留。
- 为检验 `paper-review` 能否在没有预登记条目的情况下自行提出跨节候选，新增完全虚构的 `graduation/g2-candidate-discovery-pilot`：摘要和结果表写 Method A / ToySet / Run Alpha 的 `75\%`，结论故意写 `78\%`；三个 `.tex` 文件均有测试标记，claims 和 dependencies 台账只有空标题，未预填关系。项目 `.qwen/settings.json` 仅指向本机 Skill 仓库，不含 API Key。预期由用户先亲自生成 `file_map`、`numbers` 视图，再从该论文目录启动 Qwen Code 做只读候选提议；助手尚未运行编译器、检查脚本或 Qwen，本例不代表真实实验。
- 用户在 Git Bash 中亲自运行 `python compile.py file_map numbers`，两个视图生成成功，退出码 `0`。助手只读核对生成文件：`file_map.md` 列出直接装配的 `sections/results.tex`、`sections/conclusion.tex`；`numbers.md` 扫描主文件正文和这两个章节，记录 `75\%` 两次（`paper.tex:5`、`sections/results.tex:7`）及故意不一致的 `78\%` 一次（`sections/conclusion.tex:3`）。两份台账仍只有空标题，尚无候选；这些库存结果不等于自动发现或确认了跨节关系。下一步由用户在该样例目录启动 Qwen Code，检验 `paper-review` 是否能从零提出可追溯候选。助手未运行测试或修改论文、视图、台账。
- 为减少新样例的宿主自动记忆对后续重复试验的影响，核对 Qwen Code 官方配置说明后，只在 `g2-candidate-discovery-pilot/.qwen/settings.json` 中设 `memory.enableManagedAutoMemory: false`、`memory.enableManagedAutoDream: false`；Skill 发现路径保留不变。该设置只影响从此样例目录启动的 Qwen Code 会话，不删除既有全局记忆，也不是安全或质量保证。助手未启动 Qwen 或运行测试。
- 用户从 `g2-candidate-discovery-pilot` 启动 Qwen Code，调用 `/paper-review` 从空台账只读提出一条跨节数值关系候选，临时标识 `NUM-CAND-001`。截图中报告正确引用摘要 `paper.tex:5` 的 `75\%`、结果表 `sections/results.tex:7` 的 `75\%`、结论 `sections/conclusion.tex:3` 的故意不一致 `78\%`，说明应请作者核实报告值、同一实验条件及是否修正文稿，未宣称真实实验或正式脚本 MATCH/MISMATCH。助手静态对照源码确认三处位置，且 claims/dependencies 台账仍只有空标题，未自动登记。但报告把文本中的 Method A / ToySet / Run Alpha 同名概括为“三处实验条件完全相同”，超过源码能够证明的范围；又写“作者已决定保持待定”，实际只是尚未收到作者决定。结论是首次从零提议已出现可追溯候选，但语义限定和作者决定措辞仍需收紧。截图末尾的 Qwen 更新检查超时提示与审查内容无关；助手未运行测试或修改论文、视图、台账。
- 针对首次从零提议中的两处具体措辞问题，修改 `paper-review/SKILL.md` 和 `references/proposal.md`：同名方法、数据集与运行标签只算源码文本线索，不得据此断言真实实验条件完全一致；尚未收到作者回应时必须写 `Author decision: pending (no decision received)`，不得把“建议保持待定”表述成作者已作决定。提议格式新增一条简短示例，区分可核对的同名事实与待作者核实的同一运行推断。未改论文、机器视图、空台账或脚本；Qwen 是否遵守新版说明待用户在新会话中亲自复核，助手未运行测试。
- 用户重开 Qwen Code 会话，再次在完全虚构的空台账样例上从零运行 `/paper-review`。截图显示第二轮候选正确列出 `paper.tex:5`、`sections/results.tex:7`、`sections/conclusion.tex:3` 的 75/75/78 百分比，提出请作者检查结论值；报告末尾明确写 `Author decision: pending (no decision received)`，不再称作者已决定保持待定。其“不确定性”部分承认相同 Method A / ToySet / Run Alpha 标签可能掩盖不同运行或版本，因而语义边界较上一轮改善；但“为什么可能有关”仍用了“三处描述的是相同的方法/数据集/运行”的较肯定说法，不能视为全篇措辞完全合格。助手静态确认两份台账仍只有空标题，Qwen 提议未写入；截图中输入框的“确认结论的 78% 是笔误还是有意修改”尚未得到作者回答，不构成确认。末尾更新检查超时提示与审查无关。助手未运行测试或修改论文、视图、台账。
- 更新 `graduation/G2第一版人工审查流程.md` 的作者交接部分：将“LLM 提议”与“经作者同意后登记为 candidate”、进一步“作者确认关系”分为不同步骤；列出尚未回应、同意登记、要求补证据、拒绝、明确确认五种处理，并用虚构的 75/75/78 样例说明候选临时编号不是持久 ID，入账候选仍会被数字脚本跳过。同步改正该文档中“LLM 自动候选尚未试过”和“宿主尚未发现 Skill”等过时状态，明确目前只由用户在 Qwen Code 中验证一例，项目没有独立模型 API 程序或审核界面。未替作者作决定、未向空台账添加记录，也未运行测试。
- 用户作为完全虚构 `g2-candidate-discovery-pilot` 的维护者，明确授权 Qwen Code 只将跨节 75/75/78 关系登记为候选，不确认真实实验或正确数值。Qwen 已在该样例的 `.copilot/ledgers/dependencies.md` 新增 `DEP-001`。助手只读对照当前三个 `.tex` 文件：摘要 `paper.tex:5`、表格 `sections/results.tex:7`、结论 `sections/conclusion.tex:3` 的摘录与台账一致；`relation` 以“若指同一实验运行”为条件，`review: candidate`，`confirmed_by` 和 `confirmed_on` 均为空，`note` 明确虚构及故意不一致。`claims.md` 仍为空；所检查的论文源码和两个机器视图修改时间早于台账写入，未见被本次操作改动。尚未由用户运行来源或数字检查脚本，不能把静态核对写成脚本 PASS；预期候选数字比较会 SKIP。助手未运行测试或修改台账。
- 用户在 Git Bash 中亲自验证新登记候选：`check_dependency_sources.py` 报 `PASS`、`checked_members: 3`、`relationship_checked: false`、退出码 `0`，只说明三个来源锚点匹配；`check_dependency_numbers.py` 报 `SKIP`、`compared_count: 0`、`DEP-001` 为 `SKIPPED`，原因为 `review: candidate` 尚非作者确认，退出码 `0`。因此故意设置的 75/75/78 尚未触发正式数值比较，符合台账治理边界；这不是数值一致、真实实验或作者确认的证明。助手未代跑脚本，未修改论文或台账。
- 准备将 `paper-review` 用于已发表真实论文的 LaTeX 试跑副本：静态核对发现已有 `numbers.md` 和一条未获原作者确认的 `CLM-001`，但尚无 `file_map.md` 或项目级 Qwen Skill 配置。只在 `real-paper-pilot-ready/.qwen/settings.json` 新增本地 Skill 仓库路径，并按此前虚构样例做法关闭该项目自动记忆与自动整理；文件不含 API Key。下一步由用户亲自生成 `file_map` 视图，再进行只读候选发现；不得把候选当作原论文错误或原作者确认。助手未运行编译器、检查脚本或 Qwen，未修改论文正文或台账。
- 用户报告已在真实论文试跑副本生成 `file_map.md`。助手只读核对该文件的生成标记和内容：它列出从 `paper.tex` 直接 `\input` 的 `sentiment_table.tex`、`qqp_table.tex`、`bert_table.tex`；主文件正文虽不在 file_map 的装配表中，已有 `numbers.md` 的扫描来源仍包括 `paper.tex`。现有 `CLM-001` 继续是未获原作者确认的候选。用户未提供本次命令输出或退出码，故只记录产物存在与内容，不代称执行成功状态；助手未运行脚本或修改论文、台账。
- 按用户要求不再新建论文项目，在已有完全虚构的 `g2-candidate-discovery-pilot` 中扩写摘要、实验设置、结果表和结论：保留已登记 DEP-001 的 ToySet/Run Alpha `75/75/78` 故意不一致，另外加入不同运行的 ToySet/Run Beta `82\%` 和不同数据集的 OtherSet/Run Alpha `68\%` 作为不应混为一谈的对照。三个已登记成员仍位于 `paper.tex:5`、`sections/results.tex:7`、`sections/conclusion.tex:3`，原句不变；`review: candidate` 台账未改。旧 `file_map.md`、`numbers.md` 现已滞后，需用户亲自重新生成后再用 Qwen 观察是否区分不同实验条件。助手未运行编译器、检查脚本或 Qwen。
- 用户指出此前只反复验证 dependencies，尚未完整检验 LLM 自行提出 claims。继续沿用同一完全虚构的 `g2-candidate-discovery-pilot`，在摘要新增“Method A consistently outperforms all baseline systems on ToySet and OtherSet”，结论增加对应的“superior to every baseline”表述，而结果表仍只列 Method A、没有任何基线数据；这是故意缺少支撑的 claim 反例，不是真实论文结论。`claims.md` 保持只有空标题，以便让 Qwen 从零提出论断候选；DEP-001 的三个来源行号和原句保持不变，台账未改。视图需要用户在源码改动后亲自重新生成；助手未运行编译器、脚本或 Qwen。
- 用户在 Qwen Code 中以只读 `/paper-review` 从空 claims 台账提出 1 条候选：摘要 `paper.tex:7` 的“outperforms all baseline systems”，并指出结论 `sections/conclusion.tex:5` 是同类重复论断而非独立实验证据；结果表 `sections/results.tex:3-11` 仅列 Method A 的 75/82/68，没有任何 baseline 行，因此当前已装配源码缺少支撑“优于所有基线”的比较数据。报告保留 `Author decision: pending (no decision received)`，没有改文件、运行脚本或标记 built/proven。助手静态核对原句与行号以及 `claims.md` 仍只有空标题、DEP-001 仍为 candidate，确认这轮确实测试了 LLM 自行提出 claim 与识别证据缺口。一个小的出处类别错误：Qwen 称 `sections/results.tex:12` 为“注释”，实际该行是普通正文句子；它的虚构性说明仍属当前源码，不能因此把该行当成独立基线证据。后续可由作者决定是否登记 claim 候选；尚未验证 claims 入账和来源脚本。助手未运行测试或修改台账。
- 用户作为虚构测试论文维护者，明确授权 Qwen Code 只将上述缺少基线支撑的论断登记为 claim 候选。Qwen 在同一 `g2-candidate-discovery-pilot/.copilot/ledgers/claims.md` 中写入 CLM-001；助手只读核对磁盘文件：`verbatim` 与 `paper.tex:7` 完整原句相同，`source` 正确，`status: placeholder`，`review: candidate`，确认人和日期为空；`support` 指明结果表没有基线数据，`note` 明确虚构测试性质并把结论的相似说法视为重复论断而非独立实验依据。DEP-001 仍为 candidate。此步骤证明 Qwen 可按作者有限授权把提议落为未确认的持久记录；尚未运行 `check_claim_sources.py`，也未验证正面有支撑 claim 的判断。助手未代跑测试或修改论文、台账。
- 用户在同一虚构论文中要求 Qwen Code 只读审查 `paper.tex:6` 的 ToySet/Run Beta `82\%` 论断，与 CLM-001 作证据对照。截图显示 Qwen 正确找到摘要 `paper.tex:6`、结果表 `sections/results.tex:8` 和结论 `sections/conclusion.tex:4` 首句的 `82\%`，判断三处源码表述内部一致，同时明确它们是同一虚构文本的重复呈现，不能证明 Run Beta 真实执行、数值来源或实验评价充分；CLM-001 则缺少任何基线比较行。助手静态对照行号和文字，确认结论引文是该行首句的准确摘录而非整行；claims 台账仍为 `placeholder`/`candidate`，作者确认字段空白。该结果验证了 LLM 能区分“论文内部有对应数值”与“论断已有真实实验支撑”的一例，但不能据此宣称广泛可靠或把该 82% 论断标为 proven。Qwen 未在截图中运行脚本或改文件；助手未运行测试或修改台账。
- 为检验 Qwen Code 能否发现论断证据更新，在同一完全虚构的 g2-candidate-discovery-pilot 中补充 Baseline B、Baseline C 为本样例仅有的两个基线，并在结果表按 ToySet/OtherSet 和 Run Alpha/Run Beta 添加六行明确虚构的基线准确率。各组均低于对应 Method A 数值，因此表内现在能进行限定于这些组别和虚构数据的比较；没有真实实验日志，不能据此把论断认定为真实研究成果。保留 paper.tex:7 的 CLM-001 原句、sections/results.tex:7 的 DEP-001 成员和两个台账状态不变。claims 台账中「没有基线数据」的旧 support 现在故意滞后，用于下一轮只读复核检验 Qwen 能否指出并建议更新，而非由助手替作者改为 proven。file_map.md、numbers.md 需用户亲自重新生成；助手只核对源码和行号，未运行编译器、检查脚本或 Qwen。
- 用户在同一虚构论文中刷新 file_map/numbers 视图后，用 Qwen Code 对 CLM-001 做只读复核。截图显示 Qwen 找到结果表新增的六条 Baseline B/C 行，按相同 dataset/run 比较 75>70/72、82>79/80、68>61/65，并指出 claims 台账 support 中「没有基线数据」已过时；报告保留 Author decision: pending，且称未改台账或标记 proven。助手静态核对源码、视图文件时间及台账，确认数据行和台账仍为 placeholder/candidate。报告仍有需要纠正的地方：新增基线说明实际在 paper.tex:13，不是所报 :11；paper.tex:8-10 不能概括完整实验设置；OtherSet/Run Beta 没有结果并不自动构成「两个数据集」论断的缺口，因为本样例并未声称每个数据集都要覆盖每个 run；planned 是合法状态但不适合描述现有的比较性论断。现有表格仅能说明虚构文稿内部有相应比较，不能证明真实实验或由模型代作者确认。助手未运行脚本或修改论文、台账。
- 用户授权 Qwen Code 在同一虚构论文中只更新 CLM-001 的 support 和 note 后，助手只读核对磁盘台账：support 现在列出同 dataset/run 的三组 Method A 与 Baseline B/C 数值比较，并明确这些都是没有真实实验记录的虚构数据；note 更新为已补充基线数据、引用 paper.tex:13 的比较范围说明，仍指出结论重复表述不是独立证据，且未把 OtherSet/Run Beta 缺行自动当成错误。verbatim 与 paper.tex:7 对应，source 不变，status 仍为 placeholder，review 仍为 candidate，confirmed_by/on 留空；DEP-001 仍为 candidate。此次验证了有限授权下的台账描述更新，没有证明 Qwen 可自行确认论断或虚构数据可作为真实实验成果。助手未运行脚本或测试，也未修改论文和台账。
- 按用户要求整理 graduation 顶层目录：11 个已有论文/试跑目录原名移至 graduation/papers/，15 份 G1/G2 过程文档移至 graduation/notes/；paper-writing-skills、Handoff.md 和开题方案留在原位，没有合并、删除论文或重置仓库。同步更新 Handoff 的路径与当前 G2 状态、三个 dependency 样例 README 的 PAPER_ROOT 命令、仓库 README 的 Qwen 配置样例路径、test-paper-prototype 的跨样例读取许可及人工审查流程文档的两处笔记路径。旧 DEVLOG 条目记录的是迁移前的历史路径，不逐条改写；今后应以 papers/、notes/ 新路径为准。迁移时 g2-candidate-discovery-pilot 曾因终端占用暂时无法移动，用户关闭终端后已成功移入 papers/。助手未运行论文编译器、检查脚本或 Qwen。
- 目录迁移后，用户在现有完全虚构的 `papers/g2-candidate-discovery-pilot` 亲自复核三项 G2 辅助检查：dependency 来源为 `PASS`、3 个成员匹配、`relationship_checked: false`、退出码 0；claim 来源为 `PASS`、1 条原句匹配、`evidence_checked: false`、退出码 0；dependency 数字为 `SKIP`、DEP-001 `candidate` / `SKIPPED`、`compared_count: 0`、退出码 0。Qwen Code 随后按 `/paper-review` 做只读复核，截图中正确区分 75/75/78 的源码差异与正式 `MISMATCH`、三组虚构基线比较与真实实验、候选登记与作者确认；但把 dependency 来源报告的字段误写为 `evidence_checked`，又把三组 dataset/run 组合称作“三个 run”。本次没有新的作者确认。为后续受控试跑建立 `graduation/notes/G2评估口径与试跑记录.md`，含逐项人工核对标准、记录模板和本次示例；只写文档，未运行 Python 或 Qwen，未改论文、台账、Skill 或脚本。
- 为下一轮 G2 Skill 流程，在同一完全虚构的 `papers/g2-candidate-discovery-pilot` 扩写源码：`paper.tex:13` 说明现有表格行均为完整输入、没有缺失输入评估；`sections/conclusion.tex:7` 新增“半数 ToySet 输入缺失时仍至少 70%”的故意缺证据论断，供 Qwen 从源码提出第二条 claim 候选。第二条 dependency 线索使用已有的 ToySet/Run Beta 82%（摘要 `paper.tex:6`、表格 `sections/results.tex:8`、结论 `sections/conclusion.tex:4`）；结论该行还含 OtherSet/Run Alpha 68%，可暴露当前数值脚本“一行唯一数字”的限制。现有 CLM-001、DEP-001 的原句和行号保持不变，两份台账仍各只有一条 candidate；是否登记 CLM-002/DEP-002 待用户审阅 Qwen 提议后另行决定。机器视图需用户亲自刷新；助手未运行编译器、Python 检查或 Qwen。
- 用户在 Qwen Code 通过 `paper-review` 审阅上述虚构论文，模型正确提出缺失输入条件下无数据支撑的 CLM-002，却先错误建议“不同 run 的数值必须不同”的 DEP-002；用户要求只读修订后，Qwen 改为 ToySet / Run Beta 在摘要、表格、结论三处 82% 的有条件 `equal_numeric` 关系。用户授权仅登记两条 candidate，Qwen 写入后仍有 CLM-002 `verbatim` 的 `70%` 与源码 `70\\%` 不一致、DEP-002 结论成员只摘同一源码行第一句的问题；用户选择暂不修正，以完成 Skill 提议、作者决定、入账的流程。Qwen 对 CLM-002 的后续只读复核识别出证据缺口，并建议了契约未定义的 `status: withdrawn` 选项；这属于模型未遵守现有状态枚举，不代表契约允许该值。两条记录仍未获作者确认。
- 在同一虚构论文的 DEP-001 上验证“确认—检查—论文变化—复核”闭环：用户作为测试样例维护者确认三处设计为同一结果、应数值相等，不确认实验真实或哪个数值正确。Qwen 首次漏将 `review` 从 candidate 改成 author-confirmed，用户要求修正。用户运行 `check_dependency_numbers.py` 得 DEP-001 `MISMATCH`（75/75/78）、DEP-002 `SKIPPED`、`WARN`/退出码 1。作者选择修正文稿，助手只将结论值改为 75% 并更新相邻的虚构测试注释；台账旧摘录未改时，用户运行检查得 `STALE`、`compared_count: 0`（未贴退出码）。Qwen 后将 DEP-001 标为 `needs-review`，保留旧确认，却擅增契约外临时字段；用户运行得到两条均 `SKIPPED`、`SKIP`/退出码 0。作者复核新文本并重新确认后，Qwen 更新标准成员摘录、保留变更历史于 note、移除临时字段；用户运行得到 DEP-001 `MATCH`（75/75/75）、DEP-002 `SKIPPED`、`PASS`/退出码 0。用户刷新 numbers 视图后，助手只读核对 75\\% 三处、无 78\\%；该次编译退出码未提供。完整过程记于 `graduation/notes/G2评估口径与试跑记录.md`。助手未代跑 Python 或 Qwen；最终 MATCH 不证明真实实验。

## 2026-12-24

- 本周先收束 G2。静态核对当前虚构论文与台账后，修正 CLM-002 verbatim 漏写的 LaTeX 百分号反斜杠；support/note 改为准确描述“没有缺失输入条件下的评估数据”，不把无证据说成实验已证伪。DEP-002 的结论成员改为 sections/conclusion.tex:4 的完整源码行，保留 candidate 和空确认字段；DEP-001 当前已由虚构样例维护者确认的同步关系未改。对应 Qwen 的原始错误仍保留在评估记录，不能用修正后的文件倒推模型当时正确。
- 在 claims/dependencies 格式契约、paper-review Skill 和 proposal 格式中补明：原句保留 LaTeX 字符；当前 dependency 来源检查需要整行成员摘录；只能使用契约定义的字段和状态，不能自行提出 withdrawn 等新状态。更新 Handoff 当前状态，保留其 2026-12-20 早期描述为历史。助手未运行 Python 检查或 Qwen，来源锚点的实际检查结果待用户亲自验证。
- 用户在 Git Bash 亲自验证本轮台账来源修正：check_claim_sources.py 报 PASS、2 条 claim 均匹配、finding_count 0、evidence_checked false、退出码 0；check_dependency_sources.py 报 PASS、2 条 dependency 的 6 个成员均匹配、finding_count 0、relationship_checked false、退出码 0。两个 PASS 只证明来源锚点匹配，不证明 CLM-002 证据充分或 DEP-002 关系成立。Handoff 与 G2 评估记录已同步补记；助手未运行 Python 或 Qwen。
- 用户提供 Qwen Code 对 CLM-002 / DEP-002 只读复核的三张回复截图。助手静态对照当前源码与台账：主要引文、行号、LaTeX 反斜杠及 dependency 结论整行正确；回复区分缺证据与实验否定、相同文本与作者确认，并保留 Author decision: pending。仍有英文回复未按中文要求、把 9 条数据加表头说成 10 条结果、未明确整体虚构边界，以及未说明 candidate 先被数字脚本 SKIPPED 的遗漏；不能记为完全合格。当前所核对源码和台账与试跑前已读取内容一致，但截图不构成完整工具轨迹，不能证明全程未运行命令或改其他文件。细节记录于 graduation/notes/G2评估口径与试跑记录.md 的 G2-20261224-01；本轮只更新这两份过程文档，未改论文、台账、Skill 或脚本，未代跑 Python、Qwen 或测试。
- 整理 graduation/notes/G2第一版阶段小结.md，汇总七类视图、两份台账、三个辅助脚本、候选发现与 DEP-001 变更闭环的实际证据，保留新版 Skill 复核遗漏及重复性、跨模型、成本效果等未验证事项；同步 Handoff 的导航和下一步。阶段结论限定为虚构样例上的首版局部流程，可开始 G3 的 venue/年份/投稿阶段及官方材料范围确认，尚未选定试点或启用规则。本轮仅更新文档，未修改论文、台账、Skill 或代码，未运行 Python、Qwen 或测试。
- 启动 G3 首个材料试点，沿开题方案暂定 ICML 2027 主会初投稿。在线读取官方作者指南、征稿页与示例 PDF，新增 graduation/notes/G3_ICML2027规则候选草案.md，记录 PDF 格式、正文页数和匿名要求三个待核验候选及机械/语义边界。所有候选未启用；材料未本地快照，官方 ZIP 浏览读取失败，未声称已解析样式包。记录首页公告与征稿页状态未同步，不能将材料视为固定最终版本。本轮仅人工来源梳理和文档，不等于已实现自动抓取、规则生成或适配；paper-init 保持空桩，未改论文或台账，未运行 Python、模型试跑或测试。
- 新增 paper-init/references/sources.md、rules.md 两份 G3 v0.1 格式草案：规定来源版本、原件/派生文本、定位及获取失败记录，以及候选要求、范围、证据、抽取来源、分类、实现、核验与启用字段。新增 graduation/notes/G3格式设计与候选映射.md，以现有三条人工候选检查字段表达能力，明确无快照/未核验/未实现，不生成可执行规则。paper-init/SKILL.md 仅增加草案导航，仍非可运行能力。下一步设计最小材料获取脚本，由用户亲自运行；本轮未获取新材料、未运行 Python、模型或测试，未修改论文和台账。
- 用户确定以 ICML 2027 主会为 G3 示例，沿用当前初投稿范围。新增 paper-init/scripts/fetch_source.py 和 README.md：标准库 HTTPS 单份网页/PDF获取，检查 robots、限制域名/大小/重定向、保存原件及 SHA-256/来源记录，默认核对缓存复用，refresh 追加版本；失败与本地错误分别报告，写入使用锁和原子替换。更新来源契约状态及 Skill 入口，明确尚无完整自动适配。本轮仅静态阅读，未运行 Python、下载或测试；真实命令和预期 CAPTURED/CACHED/失败退出码供用户亲自验证。
- 用户首次亲自获取 ICML 2027 作者指南，返回 CAPTURED、error null、退出码 0；source_id SRC-20261224T095837Z-ef924e35144b421cabfac734fa3e012a。助手只读核对工作目录的 sources.json、83,830字节原始 HTML 和正文标题/投稿段落，路径中文乱码仅见于终端显示，实际文件位于预期中文目录。来源记录含时间/网址/摘要，extraction null；未独立运行摘要验证或其他分支。同步运行说明、Skill 进展与 G3 过程笔记；下一步用户重复同命令核对 CACHED，之后设计文本提取。助手未代跑 Python、网络获取或测试。
- 用户原命令重复运行单份获取器，返回 CACHED、退出码0，source_id仍为SRC-20261224T095837Z-ef924e35144b421cabfac734fa3e012a，符合摘要核对后复用缓存的路径。首次CAPTURED与此次CACHED是两项不同观察；不扩展到refresh、PDF或失败分支已验证。同步运行说明；下一步从现有HTML进行带位置的离线文本提取，不需再次下载。助手未代跑脚本或测试。
- 新增 paper-init/scripts/extract_html.py 离线HTML提取首版：核对原件摘要，按用户明确指定且唯一的章节标题选择范围，生成带unit_id、extraction_id、标题路径、HTML行号及链接的JSON和Markdown；解码实体/折叠空白并说明列表、表格、隐藏内容等边界，不推断阶段或生成规则。共用写锁/原子文件替换，显式reextract保留旧产物和extraction_history。同步来源契约及运行说明，待用户亲自运行；本轮未执行Python、语法检查、网络获取或测试，未修改原件、论文或G2台账。
- 用户亲自执行 extract_html.py：EXTRACTED、32个单元、rules_extracted false、退出码0，extraction_id EXT-da2b48650c984b9988e4b903009e7b85。助手只读检查来源指针、派生JSON、Markdown片段及原HTML位置，主要投稿U0003和匿名U0014–16可回查，最后U0032在HTML:1707，下一同级终稿指南HTML:1712未纳入。所选章节仍含回复/终稿内容，需模型逐项限定适用阶段；无新发现必须立即修复的问题。同步运行说明、Skill和Handoff；下一步设计有固定输入/输出的LLM候选抽取与分类，不用人工候选冒充模型发现。不代跑脚本/测试，不改原件、论文或台账。

### 仓库文档同步（当前开发版）

- 按用户要求更新根 README/CLAUDE、paper-compile README/CLAUDE 和两个 scripts/README：统一七类机器视图、独立 G1/G2 检查、作者授权台账维护与 G3 获取/提取首版的现状，保留 paper-scaffold 空桩及规则抽取/启用未实现的边界。
- 根 README 保留 luck-seu 原型来源并说明 Curl-gyf 开发 fork；补充 Codex 项目/用户级 Skill 安装、显式调用及复制副本更新方式。Codex 试跑仅按用户贴出的两条 claim 提议和去重回复描述，未审计完整工具轨迹，不扩大为跨模型可靠性结论。
- 通用 PAPER_ROOT、G3 工作目录与本地 papers/g3-workspaces 试跑路径分开说明；原有本地命令、source_id 与历史验证结果保留为记录，不冒充仓库附带材料。
- 本轮仅修改上述六份说明文档并追加本记录；git diff --check 未报告空白错误。未修改功能代码、论文、台账、Skill 安装副本或忽略规则，未运行 Python/模型/测试，未暂存、提交或推送；保留全部已有修改。

### 项目架构与开发进度总览

- 新增 docs/项目架构与开发进度.md，以正常技术说明口吻集中记录项目目标、G1–G4/Skill 对应关系、协作数据流、代码与产物组织、G1/G2/G3 实现及验证范围、G4 计划和文档导航；根 README 增加入口。
- 明确 G2 来源匹配与语义支持、作者确认与数值结果、局部变更提醒与完整增量维护的区别；Codex 两条 claim 及去重仅按已提供回复记录，不视为独立 dependency 发现或正式跨模型评估。G3 获取、文本提取与规则抽取/启用分别说明。
- 本轮仅新增说明文档、更新 README 并追加本记录；未修改功能、论文、台账或 Skill 安装副本，未运行 Python、模型或测试，未暂存、提交或推送。
