# G3 来源记录契约草案 v0.1

状态：设计草案；fetch_source.py 的一次网页获取及缓存复用已由用户运行验证；extract_html.py 首版已编写、待用户运行。尚无独立来源验证器。本文件不启用规则，也不改变 G2 台账格式。配套规则见 rules.md。

## 目的与载体

来源记录说明官方材料从哪里获取、保存了哪个版本、文本如何定位。未来试点包拟含 sources.json、rules.json、原始材料目录 raw/ 和派生文本目录 text/；这些是方案，尚未自动创建。不要将某篇论文或某个会议的实际材料写入可复用 Skill 包。

sources.json 顶层为 schema_version（当前 "0.1"）和 sources 数组。JSON 使用 UTF-8，无注释。未知值用 null，未知列表用空数组并在 notes 说明；不得编造成功时间或哈希。

## 每个来源的字段

| 字段 | 类型与含义 |
|---|---|
| source_id | 稳定字符串；每个获取版本一个 ID。新版本新建记录，不覆盖旧证据。 |
| venue / year / track | 字符串、整数、字符串；材料所属范围，无法确定用 null。 |
| kind | web / pdf / sty / bst / archive。 |
| url / final_url | 原始链接、实际重定向后的链接；后者未获取时为 null。 |
| discovered_at | 首次发现的 ISO 日期；它不等于获取原件时间。 |
| retrieved_at | 实际保存原件的带时区时间；未保存为 null。 |
| capture_status | located / captured / failed；在线读到但未保存原件仍为 located。 |
| raw_path / sha256 | 相对试点包根目录的原始文件路径及原始字节摘要；未保存均为 null。摘要仅用于版本完整性校验。 |
| official_basis | 官方身份依据，例如由官方指南链接到的模板；不能仅由 URL 名称猜测。 |
| declared_version | 材料自报修订号；没有则为 null，年份不能代替修订号。 |
| parent_source_id / member_path | 解包文件的压缩包来源 ID 和包内相对路径；其他材料均为 null。 |
| extraction | null 或包含 tool、tool_version、text_path、text_sha256 的对象。记录实际文本转换步骤；未转换不得填写已执行。 |
| error / notes | null 或字符串；错误事实及版本/覆盖限制。 |

located 不代表离线可复现。captured 要求实际原件、获取时间和摘要齐全；failed 记录失败原因，不伪造快照。模板包已保存也不代表成员已解析；成员单独登记并指向包版本。

## 文本证据的定位

未来 text/ 派生文本使用有稳定 unit_id 的单元清单。网页保留标题路径、段落原文；PDF 使用从 1 开始的物理页码和页内单元，不能只用印刷页码；sty/bst 使用原文件行号。页眉、断词、双栏顺序等转换会影响证据，应记录限制并允许回看原件。

规则证据的 locator 类型为 web、pdf 或 code，含 section、physical_page、line_start、line_end、unit_id；不适用项为 null。引文必须来自所指版本与位置。来源指针匹配只说明出处可定位，不证明解释忠实或规则完整。

### HTML 派生文本首版

extract_html.py 输出 JSON（权威派生产物）和 Markdown（阅读预览）。JSON 含 source_id、raw_sha256、extraction_id、tool/tool_version、encoding、selected_section、limitations、units。每个 unit 含 unit_id、tag、text、section 标题路径数组、line_start/line_end（原始 HTML 的 1 起始行号）、links（原始 href，未访问）。

text 会解码 HTML 实体并折叠空白、去除行内标记，不是 HTML 字节原文。未来引文匹配须明确针对该版本派生 text，并可回查 raw；不得用字符串规范化掩盖语义变化。表格可能被压平，嵌套列表可能分段；只有受支持块被采集，不能声称完整复制所有可见内容。

unit_id 仅在同一个 extraction_id 内稳定；不同提取参数或版本不可按同名 U0001 认为是同一证据。为规则 evidence 的 locator 新增可选 extraction_id，引用派生单元时必须填写，并在该产物查找单元。

extraction 对象在已有字段基础上增加 extraction_id、preview_path、encoding、selected_section。text_sha256 指向 JSON 字节，不是 Markdown。原件不变。再次提取须显式 --reextract，保留旧文件并将旧 extraction 对象追加到可选 extraction_history 数组，最新指针才更新；旧规则仍需引用旧 extraction_id，不自动迁移或认可新文本。

## 获取器未来应遵守的边界

优先官方发布渠道，遵守抓取限制并缓存；获取失败明确记录，不绕过访问限制。安全解包，拒绝越出目标目录的包内路径。版本变化保留旧材料，标出待复核的引用，不自动更新已核验规则。
