# G3 材料获取与离线 HTML 提取（开发中）

fetch_source.py 使用 Python 3.9+ 标准库，保存用户指定的 HTTPS 网页或 PDF，并按 references/sources.md 写 sources.json。它不搜索会议、不解析正文或模板、不抽取和启用规则。官方身份依据由用户提供；工具不自动认证官方政策。

## 通用运行方式：Git Bash

从工具仓库运行，将材料保存在仓库外自选目录；网址及元数据替换为自己的目标材料：

```bash
cd /path/to/paper-writing-skills
python paper-init/scripts/fetch_source.py \
  --url 'https://official.example/author-instructions' \
  --output '/path/to/venue-workspace' \
  --venue YOUR_VENUE --year 2027 --track main --kind web \
  --official-basis 'Describe the official source you selected'
```

以上网址是占位示例。获取后，从输出或 sources.json 取得实际 source_id，
选择原件中确实存在且唯一的章节标题，再离线提取：

```bash
python paper-init/scripts/extract_html.py \
  --root '/path/to/venue-workspace' \
  --source-id 'SRC-replace-with-your-captured-source-id' \
  --section 'Exact heading in the captured HTML'
```

下列 `../g3-workspaces/...`、本机路径和 source_id 仅记录开发者的本地
ICML 试跑，不随仓库提供。其他使用者应使用自己的目录和获取结果；
不要把本地原件 ID 当作通用参数。

## 本地 ICML 首次运行记录：Git Bash

```bash
cd /c/Users/34923/Desktop/大四/graduation/paper-writing-skills
python paper-init/scripts/fetch_source.py \
  --url 'https://icml.cc/Conferences/2027/AuthorInstructions' \
  --output '../g3-workspaces/icml2027-main-initial' \
  --venue ICML --year 2027 --track main --kind web \
  --official-basis 'ICML official website, 2027 Author Instructions'
echo $?
```

首次成功预期：JSON status 为 CAPTURED，退出码 0；工作目录中出现 sources.json 和 raw/SRC-….html。extraction 为 null，没有 rules.json。读取及保存不等于核验政策解释。

重复命令默认核对已有原件摘要并返回 CACHED/0，不联网、不追加版本；缓存表示当时保存的版本，不表示官网目前仍相同。加 --refresh 才重新获取并追加独立版本，旧记录和原件不覆盖。首次脚本运行日期只代表工具发现日期，不冒充早期人工查阅日期。

## 参数及限制

- --url、--output、--venue、--year、--track、--kind、--official-basis 必填；会议元数据为用户提供，未自动验证。初投稿范围当前由工作目录说明，尚未抽出规则。
- 初始 URL 域名默认允许；跨域重定向须明确增加 --allow-host 域名。仅 HTTPS，不绕过 TLS 验证或登录限制。
- 获取材料及其重定向目的地前检查 robots.txt；404 表示未找到公开约束；其他失败或禁止则停止。发现抓取间隔/速率限制时首版停止，不自行忽略；不提供批量抓取。
- robots 请求最多 1 MiB，材料最多 10 MiB；每次网络操作超时 30 秒，重定向有上限，没有自动重试。返回 HTML 仍可能是挑战页，须人工打开核对；PDF 只检查文件头，不保证可解析。
- FETCH_FAILED/1：获取、访问策略、内容类型或大小等失败，向 sources.json 追加 failed 记录，原件路径和摘要为 null。
- ERROR/2：参数、已有记录、缓存完整性或本地写入错误。拒绝改坏已有清单；若原件已写而清单提交失败，可能留下未登记原件，应人工核对。
- 临时文件和锁用于避免半写与并发覆盖。遇到 .fetch.lock 不自动删除；进程异常退出可能留锁，先确认没有获取进程再处理。
- 不解包 ZIP，不读取 .sty/.bst，不设置任何候选为已核验，不检查论文合规。

## 本轮验证状态

### 离线 HTML 文本提取（一次章节提取已由用户运行）

用途：从已保存并核对摘要的网页原件中按精确标题选择一节，输出标题、段落、列表等文本块及原始行号。不联网、不修改原件、不生成规则。只支持 HTML，不支持 PDF、ZIP、sty/bst；输出范围由标题限定，不代表自动识别投稿阶段。

在 Git Bash 运行：

```bash
cd /c/Users/34923/Desktop/大四/graduation/paper-writing-skills
python paper-init/scripts/extract_html.py \
  --root '../g3-workspaces/icml2027-main-initial' \
  --source-id 'SRC-20261224T095837Z-ef924e35144b421cabfac734fa3e012a' \
  --section 'Submitting A Paper to ICML'
echo $?
```

预期 EXTRACTED/0，unit_count 为实际提取数，rules_extracted: false。生成 text/EXT-….json、text/EXT-….md，并更新该来源的 extraction 指针和派生 JSON 摘要。HTML 原件及 raw_sha256 保留。之后人工核对输出中的正文、章节、HTML 行号，不能仅凭 EXTRACTED 判断提取完整正确。

2026-12-24 用户运行上述命令得 EXTRACTED/0、32 个单元、rules_extracted:false；extraction_id 为 EXT-da2b48650c984b9988e4b903009e7b85。助手只读核对 JSON、Markdown 片段及原件：U0001 对应 HTML:1639 章节标题，U0003 对应 :1645 投稿段落，U0014–U0016 对应 :1671/:1673/:1675 匿名说明，U0032 对应 :1707；下一同级终稿详细指南从 :1712 起，未纳入。来源 extraction 指针已登记。章节内部仍含作者回复与终稿段落，不能将所有单元当作初投稿规则。本观察不验证所有 HTML 边界、重复提取或错误分支；助手未代跑脚本。

选择逻辑：标题文本精确匹配且必须唯一，从该标题到下一个同级或更高级标题前为止，保留前序标题路径。本例选择 Submitting A Paper to ICML，范围内仍可能出现 camera-ready 等阶段措辞，后续抽取规则必须按原文区分，不能将其全部认定为初投稿规则。

跳过 head/script/style/nav/header/footer/template 和显式 hidden/aria-hidden 块。将 HTML 实体转换为字符并折叠空白；不做浏览器布局渲染、不处理 CSS 隐藏、JavaScript 内容或 OCR。表格行被压平、列表可能拆段；Markdown 是预览，JSON 保留单元和 href。若页面缺少受支持块，不能把空输出称为无规则。

默认 UTF-8（接受 BOM），遇到无法解码内容直接 ERROR/2；其他编码需显式 --encoding。原件缺失、摘要变化、章节缺失或重名、只有标题没有正文、锁占用或写入失败均 ERROR/2。已存在提取记录时拒绝覆盖；仅显式 --reextract 才追加新版本，保留旧文件和 extraction_history。单元引用必须结合 extraction_id。

与获取器共用 .fetch.lock，避免同时更新 sources.json；异常终止可能留锁，应先核实进程。文件写入分别原子提交，但不是跨文件事务；中途失败可能留下未登记派生文件，不能据其存在推定来源记录已更新。原始网页最多 10 MiB。助手未运行 Python、语法检查或测试。

### 获取器已观察结果

2026-12-24 用户亲自执行上述网页获取命令，返回 CAPTURED、error: null、退出码 0。助手只读核对 sources.json 和 83,830 字节 HTML，找到 ICML 2027 标题和 Paper Submissions 正文。随后用户原命令重复运行，返回 CACHED、相同 source_id（SRC-20261224T095837Z-ef924e35144b421cabfac734fa3e012a）、退出码 0，符合摘要匹配后复用缓存的实现路径。两项观察不代表其他分支或规则抽取已验证。refresh、PDF、获取失败等分支仍待安排验证；助手未运行脚本、下载或测试。
