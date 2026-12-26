# G3 规则候选契约草案 v0.1

状态：设计草案；无解析器、分类器、生成器或执行器实现。来源格式见 sources.md。本文新增 G3 格式，不修改 claims/dependencies 契约。

## 输入输出与分工

抽取器输入已登记材料及带位置的文本，输出要求、适用范围、条件、例外和引文。分类器在此基础上提出执行方式、所需输入及无法判断的情况。两阶段结果分别保留；引用核对、语义核验、实现可用性与运行授权是不同事实。

rules.json 顶层为 schema_version（"0.1"）和 rules 数组。下面为首版字段；未知标量用 null，未知列表用空数组并在 open_questions 解释。阶段没有完成也保留其字段，使用 null/空值，不伪称已执行。

| 字段 | 格式与含义 |
|---|---|
| rule_id | 稳定 ID；更新保留旧版本，不复用 ID 表示不同要求。 |
| revision | 正整数，从 1 开始；修改含义、范围或来源时增加。 |
| scope | venue、year、track、stage（initial_submission / camera_ready / other / unknown）、artifact（如 main_manuscript）。unknown 和 null 不得当作所有阶段通用。 |
| requirement | 人可阅读的完整要求。 |
| obligation | must / should / may / unclear；不得把推荐升级为强制。 |
| conditions / exceptions | 字符串数组；触发前提和明确例外，不能漏掉计页排除范围。 |
| evidence | 对象数组，每项含 source_id、quote、locator；定位格式见 sources.md。引文保留原文，不将解释放入 quote。 |
| origin | method（manual / llm）、run_id、host、model、prompt_ref；如非模型抽取，相关项为 null。标明模型结果和人工样例。 |
| classification | mode（mechanical / semantic / mixed / undetermined）、rationale、required_inputs 数组、unavailable_when 数组。 |
| implementation | kind（config / script / rulebook / none）、target、parameters 对象、status（not_implemented / draft / validated）。target 未存在时 null；脚本产生的候选位置不自动等于违规。 |
| validation | source_anchor（not_checked / matched / mismatch / unavailable）、interpretation（pending / verified / rejected / conflict）、reviewed_by、reviewed_at、note。未核验者和时间为 null；LLM 不代填人工核验。 |
| enabled | 布尔值；抽取结果固定 false。 |
| activation | null 或授权人、时间、明确范围和理由的对象；当前阶段保持 null。 |
| open_questions | 字符串数组；缺失材料、冲突与实现限制。 |

## 三种典型分类

PDF 格式：mechanical；需要提交文件；没有文件时无法判断，不能据此报告违规。

正文页数：正文范围未解决时 mixed；比较可机械执行，但实际输入须含排版 PDF 及对应正文边界。不得把 PDF 总页数充当正文页数。

匿名：mixed；机械部分列线索，语义部分核对是否暴露身份。不能以未命中身份名单推导匿名合格。

## 启用与维护约束

来源原件未固定、证据缺失或冲突未解决、范围未知、interpretation 尚未 verified、实现未 validated 或无明确启用授权时，enabled 必须 false。满足条件仍不自动启用。混合规则必须说明机械部分和语义部分各自覆盖范围，无法完成的一侧不能被默认为通过。

matched 只表示原文锚点匹配。verified 只表示核验者认可当前解释与范围；不表示检查器正确，也不表示某篇论文合规。检查结果另行报告，不写进规则的 enabled 或 interpretation 字段。

同一材料两次模型抽取应分别记录 run_id、模型与提示版本，保留差异；两次一致不自动设 verified。不同官方材料矛盾设 conflict，交人工处理，不自动以某一来源覆盖另一来源。

## 当前设计的验证方式

现阶段仅人工对照字段是否能表达现有 C01–C03；不声称存在 JSON Schema 或机器校验。未来验证器至少检查字段枚举、ID 引用、来源文件与摘要、引文位置、启用前置条件，并明确这些检查不评价自然语言解释正确性。
