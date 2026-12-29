export type BasisKindMeta = {
  label: string;
  description: string;
};

export type ReferenceCategory =
  | "security_standard"
  | "official_doc"
  | "linter_benchmark"
  | "literature"
  | "other";

export type ReferenceLink = {
  label: string;
  href: string;
};

export type ParsedRuleReference = {
  raw: string;
  category: ReferenceCategory;
  categoryLabel: string;
  badgeClass: string;
  sourceTag: string;
  zhSummary: string;
  links: ReferenceLink[];
};

export const BASIS_KIND_META: Record<string, BasisKindMeta> = {
  literature_and_language_docs: {
    label: "语言规范与学术/安全依据",
    description: "基于 Python 语言官方文档、主流安全弱点库（CWE/Bandit）或软件工程研究制定。",
  },
  literature_inherited: {
    label: "学术实证研究继承",
    description: "直接继承同行评审与软件协同演化领域的公开实证研究结论。",
  },
  framework_docs: {
    label: "框架官方文档规范",
    description: "直接依据对应 Web / ORM 框架官方文档中明确的运行时行为与安全边界定义。",
  },
  framework_docs_and_project_constraints: {
    label: "框架规范与工程契约",
    description: "结合框架官方文档与真实后端服务的接口兼容性、数据契约约束制定。",
  },
  framework_docs_and_security_standards: {
    label: "框架规范与安全标准",
    description: "结合框架官方机制与 OWASP / MITRE CWE 等权威安全标准制定。",
  },
  framework_docs_and_owasp: {
    label: "框架规范与 OWASP 标准",
    description: "结合框架鉴权/路由机制与 OWASP API Security Top 10 安全准则制定。",
  },
  framework_docs_and_cwe: {
    label: "框架规范与 CWE 弱点库",
    description: "结合框架数据校验/查询文档与 MITRE CWE 常见软件弱点分类制定。",
  },
  framework_docs_and_schema_evolution: {
    label: "框架规范与模式演化原则",
    description: "结合数据模型文档、OpenAPI 规范与数据模式向后兼容演化原则制定。",
  },
  framework_docs_and_api_evolution: {
    label: "框架规范与 API 演化标准",
    description: "结合框架路由契约、OpenAPI 规范与 REST API 破坏性变更分类制定。",
  },
  framework_docs_and_reliability: {
    label: "框架规范与并发可靠性实践",
    description: "结合异步并发框架文档与生产环境阻塞/资源耗尽反模式标准制定。",
  },
  framework_docs_and_architecture: {
    label: "框架规范与架构装配基线",
    description: "结合框架路由/中间件装配机制与 OWASP 安全配置基线制定。",
  },
  software_engineering_research_and_project_data: {
    label: "软件工程研究与变更度量",
    description: "结合代码评审规模效应研究与工程变更复杂度经验阈值制定。",
  },
};

export function basisKindMeta(kind?: string | null): BasisKindMeta {
  if (!kind) {
    return {
      label: "规则依据",
      description: "记录该规则立项所参考的权威文档、行业标准或工程约束。",
    };
  }
  return (
    BASIS_KIND_META[kind] ?? {
      label: kind.replace(/_/g, " "),
      description: "记录该规则立项所参考的技术规范、标准或工程依据。",
    }
  );
}

const REFERENCE_CATEGORY_META: Record<
  ReferenceCategory,
  { label: string; badgeClass: string }
> = {
  security_standard: {
    label: "安全标准",
    badgeClass: "border-[#ff8182]/65 bg-[#ffebe9] text-[#b4232a]",
  },
  official_doc: {
    label: "官方文档",
    badgeClass: "border-[#b6d8fc] bg-[#ddf4ff]/70 text-[#075ebf]",
  },
  linter_benchmark: {
    label: "静态工具标杆",
    badgeClass: "border-[#d8b9ff] bg-[#fbefff] text-[#6639ba]",
  },
  literature: {
    label: "规范与文献",
    badgeClass: "border-[#d4a72c]/55 bg-[#fff8c5]/70 text-[#7d5500]",
  },
  other: {
    label: "工程参考",
    badgeClass: "border-[#d0d7de] bg-[#f6f8fa] text-[#526478]",
  },
};

const CWE_ZH_LABELS: Record<string, string> = {
  "CWE-20": "输入验证不当（缺少或削弱边界校验）",
  "CWE-78": "操作系统命令注入风险",
  "CWE-89": "SQL 注入风险（绕过参数化查询）",
  "CWE-95": "动态代码求值注入风险（eval/exec）",
  "CWE-200": "敏感信息意外暴露",
  "CWE-295": "TLS / 证书校验不当（易遭中间人攻击）",
  "CWE-306": "关键接口缺少身份认证",
  "CWE-390": "捕获异常后静默忽略、未做任何处理",
  "CWE-396": "异常捕获过于宽泛（裸 except / 捕获基类）",
  "CWE-400": "未受控的资源消耗（如无超时请求阻塞线程）",
  "CWE-502": "不安全的反序列化（pickle / yaml.load 等）",
  "CWE-561": "不可达的死代码",
  "CWE-617": "生产路径依赖可被优化移除的断言（assert）",
  "CWE-639": "对象级越权访问风险（绕过属主过滤）",
  "CWE-770": "无上限或无限流的资源分配（如关闭分页/限流）",
  "CWE-772": "资源生命周期释放缺失（文件句柄未关闭）",
  "CWE-798": "源码中硬编码凭据或密钥",
  "CWE-862": "缺少功能级授权检查",
  "CWE-915": "对象属性批量赋值控制不当（如 fields='__all__'）",
  "CWE-942": "过于宽松的跨域（CORS）信任策略",
  "CWE-1188": "不安全的默认配置初始化",
};

const OWASP_API_ZH: Record<string, string> = {
  API1: "对象级越权访问（BOLA）",
  API2: "失效的身份认证",
  API3: "对象属性级越权与过度暴露（BOPLA）",
  API4: "无限制的资源消耗（缺分页/限流/超时）",
  API5: "功能级越权访问（BFLA）",
  API8: "安全配置错误（如宽松 CORS / 调试配置）",
  API9: "不当的接口资产与路由管理",
};

const OWASP_WEB_ZH: Record<string, string> = {
  A02: "加密机制失效（含弱 TLS 校验与硬编码密钥）",
  A03: "注入风险（SQL / 命令 / 代码注入）",
  A07: "身份识别与认证失效",
};

const PYLINT_LINKS: Record<string, { href: string; zh: string }> = {
  R1702: {
    href: "https://pylint.readthedocs.io/en/latest/user_guide/messages/refactor/too-many-nested-blocks.html",
    zh: "Pylint R1702：代码块嵌套过深的可维护性重构提示",
  },
  W0102: {
    href: "https://pylint.readthedocs.io/en/latest/user_guide/messages/warning/dangerous-default-value.html",
    zh: "Pylint W0102：函数默认参数使用可变容器的经典缺陷检查",
  },
  W0101: {
    href: "https://pylint.readthedocs.io/en/latest/user_guide/messages/warning/unreachable.html",
    zh: "Pylint W0101：return/raise 之后的不可达语句检查",
  },
};

const BANDIT_ZH: Record<string, string> = {
  B101: "Bandit B101：检测生产代码中使用 assert 语句",
  B105: "Bandit B105：检测硬编码密码字面量",
  B113: "Bandit B113：检测 HTTP 请求缺少 timeout 超时参数",
  B307: "Bandit B307：检测危险的 eval 动态求值调用",
  B501: "Bandit B501：检测 requests 调用显式关闭证书校验（verify=False）",
  B602: "Bandit B602：检测 subprocess 开启 shell=True 带来的命令注入风险",
};

const PEP_ZH: Record<string, string> = {
  "8": "Python PEP 8：官方编码风格与异常处理建议",
  "20": "Python PEP 20：Python 之禅（显式优于隐式，错误绝不应静默放过）",
  "343": "Python PEP 343：with 上下文管理器协议（保证资源及时释放）",
};

type DocEntry = {
  match: RegExp;
  sourceTag: string;
  zh: string;
  linkLabel: string;
  href: string;
};

const OFFICIAL_DOCS: DocEntry[] = [
  {
    match: /Django REST [Ff]ramework|\bDRF\b/i,
    sourceTag: "DRF 官方文档",
    zh: "Django REST framework 官方文档中的序列化器、视图集、分页或权限契约规范。",
    linkLabel: "DRF 官方文档",
    href: "https://www.django-rest-framework.org/",
  },
  {
    match: /django-cors-headers/i,
    sourceTag: "django-cors-headers",
    zh: "django-cors-headers 跨域安全配置文档（限制通配符来源放行）。",
    linkLabel: "django-cors-headers",
    href: "https://github.com/adamchainz/django-cors-headers",
  },
  {
    match: /\bDjango\b/i,
    sourceTag: "Django 官方文档",
    zh: "Django 官方文档中关于 ORM、迁移操作、信号机制、安全中间件或配置的说明。",
    linkLabel: "Django 文档",
    href: "https://docs.djangoproject.com/en/stable/",
  },
  {
    match: /\bFastAPI\b/i,
    sourceTag: "FastAPI 官方文档",
    zh: "FastAPI 官方文档中关于路由依赖注入、响应模型、异步并发或中间件的规范。",
    linkLabel: "FastAPI 文档",
    href: "https://fastapi.tiangolo.com/",
  },
  {
    match: /\bPydantic\b/i,
    sourceTag: "Pydantic 官方文档",
    zh: "Pydantic V2 官方文档中关于模型必填字段、校验器与配置管理的契约说明。",
    linkLabel: "Pydantic 文档",
    href: "https://docs.pydantic.dev/latest/",
  },
  {
    match: /\bSQLAlchemy\b/i,
    sourceTag: "SQLAlchemy 官方文档",
    zh: "SQLAlchemy 2.0 官方文档中关于 ORM 列约束、级联策略或参数化文本查询的规范。",
    linkLabel: "SQLAlchemy 文档",
    href: "https://docs.sqlalchemy.org/en/20/",
  },
  {
    match: /\bAlembic\b/i,
    sourceTag: "Alembic 官方文档",
    zh: "Alembic 官方迁移文档中关于表结构变更、可逆降级与安全锁操作的规范。",
    linkLabel: "Alembic 文档",
    href: "https://alembic.sqlalchemy.org/en/latest/",
  },
  {
    match: /\bRequests\b/i,
    sourceTag: "Requests 官方文档",
    zh: "Requests 官方文档明确指出：几乎所有生产代码都应显式设置 timeout，防止请求无限期挂起。",
    linkLabel: "Requests Timeouts 文档",
    href: "https://requests.readthedocs.io/en/latest/user/quickstart/#timeouts",
  },
  {
    match: /\bOpenAPI\b/i,
    sourceTag: "OpenAPI 3.1 规范",
    zh: "OpenAPI 3.1.0 接口契约规范中关于路径、请求/响应 Schema 向后兼容性的定义。",
    linkLabel: "OpenAPI 3.1.0",
    href: "https://spec.openapis.org/oas/v3.1.0",
  },
  {
    match: /\bPostgreSQL\b/i,
    sourceTag: "PostgreSQL 官方文档",
    zh: "PostgreSQL 官方并发控制文档，说明事务边界与显式行锁（SELECT FOR UPDATE）行为。",
    linkLabel: "PostgreSQL 文档",
    href: "https://www.postgresql.org/docs/current/explicit-locking.html",
  },
  {
    match: /\bPython\b|pathlib\.Path\.open|urllib\.request/i,
    sourceTag: "Python 官方文档",
    zh: "Python 语言参考与标准库官方文档中关于语法语义、资源管理或标准库参数行为的规定。",
    linkLabel: "Python 官方文档",
    href: "https://docs.python.org/3/",
  },
];

function dedupeLinks(links: ReferenceLink[]): ReferenceLink[] {
  const seen = new Set<string>();
  const out: ReferenceLink[] = [];
  for (const link of links) {
    if (seen.has(link.href)) continue;
    seen.add(link.href);
    out.push(link);
  }
  return out;
}

export function parseRuleReference(raw: string): ParsedRuleReference {
  const trimmed = raw.trim();
  const links: ReferenceLink[] = [];
  const summaryParts: string[] = [];

  // 1. Direct URL
  if (/^https?:\/\//i.test(trimmed)) {
    links.push({ label: "打开原链接", href: trimmed });
  }

  // 2. MITRE CWE codes
  const cweMatches = Array.from(new Set(trimmed.match(/CWE-\d+/g) ?? []));
  for (const code of cweMatches) {
    const num = code.slice(4);
    links.push({ label: `MITRE ${code}`, href: `https://cwe.mitre.org/data/definitions/${num}.html` });
    const desc = CWE_ZH_LABELS[code];
    summaryParts.push(desc ? `${code}：${desc}` : `MITRE ${code} 软件弱点条目`);
  }

  // 3. OWASP API / Web Top 10
  const hasOwaspApi = /OWASP\s+API\s+Security/i.test(trimmed);
  const hasOwaspWeb = /OWASP\s+Top\s+10/i.test(trimmed);
  if (hasOwaspApi) {
    links.push({
      label: "OWASP API Top 10:2023",
      href: "https://owasp.org/API-Security/editions/2023/en/0x11-t10/",
    });
    const apiCodes = Array.from(new Set(trimmed.match(/\bAPI\d+\b/g) ?? []));
    const descs = apiCodes.map((c) => (OWASP_API_ZH[c] ? `${c} ${OWASP_API_ZH[c]}` : c));
    summaryParts.push(
      descs.length
        ? `OWASP API 安全标准：${descs.join("；")}`
        : "OWASP API Security Top 10:2023 安全风险标准",
    );
  } else if (hasOwaspWeb) {
    links.push({ label: "OWASP Top 10:2021", href: "https://owasp.org/Top10/" });
    const webCodes = Array.from(new Set(trimmed.match(/\bA0\d\b/g) ?? []));
    const descs = webCodes.map((c) => (OWASP_WEB_ZH[c] ? `${c} ${OWASP_WEB_ZH[c]}` : c));
    summaryParts.push(
      descs.length
        ? `OWASP Web 安全标准：${descs.join("；")}`
        : "OWASP Top 10:2021 应用安全标准",
    );
  }

  // 4. Static linter benchmarks (Bandit / Ruff / Pylint)
  const banditMatches = Array.from(new Set(trimmed.match(/Bandit\s+(B\d+)/g) ?? []));
  for (const m of banditMatches) {
    const code = m.split(/\s+/)[1];
    links.push({
      label: `Bandit ${code}`,
      href: "https://bandit.readthedocs.io/en/latest/plugins/index.html",
    });
    summaryParts.push(BANDIT_ZH[code] ?? `Bandit ${code} Python 安全检查标杆规则`);
  }

  const ruffMatch = trimmed.match(/Ruff\s+([A-Z]+\d+(?:\/[A-Z]+\d+)*)/);
  if (ruffMatch) {
    links.push({ label: `Ruff ${ruffMatch[1]}`, href: "https://docs.astral.sh/ruff/rules/" });
    summaryParts.push(`Ruff ${ruffMatch[1]}：Python 静态检查标杆规则（异步阻塞/代码质量）`);
  }

  const pylintMatch = trimmed.match(/Pylint\s+([A-Z]\d+)/);
  if (pylintMatch) {
    const code = pylintMatch[1];
    const entry = PYLINT_LINKS[code];
    links.push({
      label: `Pylint ${code}`,
      href: entry?.href ?? "https://pylint.readthedocs.io/en/latest/user_guide/messages/index.html",
    });
    summaryParts.push(entry?.zh ?? `Pylint ${code} 静态分析标杆规则`);
  }

  // 5. Python PEP
  const pepMatches = Array.from(new Set(trimmed.match(/PEP\s+(\d+)/g) ?? []));
  for (const m of pepMatches) {
    const num = m.split(/\s+/)[1];
    links.push({
      label: `PEP ${num}`,
      href: `https://peps.python.org/pep-${num.padStart(4, "0")}/`,
    });
    summaryParts.push(PEP_ZH[num] ?? `Python 官方增强提案 PEP ${num}`);
  }

  // 6. Academic DOI
  const doiMatch = trimmed.match(/DOI\s+([^\s,;]+)/i);
  if (doiMatch) {
    const doi = doiMatch[1].replace(/[.)]+$/, "");
    links.push({ label: `DOI 原文`, href: `https://doi.org/${doi}` });
    summaryParts.push("软件工程同行评审/实证研究学术论文，可通过 DOI 检索原文。");
  }

  // 7. Official documentation hub match
  const matchedDoc = OFFICIAL_DOCS.find((doc) => doc.match.test(trimmed));
  if (matchedDoc && links.length === 0) {
    links.push({ label: matchedDoc.linkLabel, href: matchedDoc.href });
  }

  // Determine primary category & source tag
  let category: ReferenceCategory = "other";
  let sourceTag = "工程参考";

  if (cweMatches.length > 0 || hasOwaspApi || hasOwaspWeb) {
    category = "security_standard";
    sourceTag =
      hasOwaspApi || hasOwaspWeb
        ? cweMatches.length > 0
          ? "OWASP & CWE"
          : "OWASP 标准"
        : banditMatches.length > 0
          ? "Bandit & CWE"
          : "MITRE CWE";
  } else if (banditMatches.length > 0 || ruffMatch || pylintMatch) {
    category = "linter_benchmark";
    sourceTag = banditMatches.length > 0 ? "Bandit" : ruffMatch ? "Ruff" : "Pylint";
  } else if (
    doiMatch ||
    pepMatches.length > 0 ||
    /Kleppmann|Fowler|Sadalage|SmartBear|Koc et al\.|OpenAPI/i.test(trimmed)
  ) {
    category = "literature";
    if (pepMatches.length > 0) sourceTag = "Python PEP";
    else if (/OpenAPI/i.test(trimmed)) sourceTag = "OpenAPI 规范";
    else if (doiMatch) sourceTag = "学术论文";
    else sourceTag = "工程专著与研究";
  } else if (matchedDoc) {
    category = "official_doc";
    sourceTag = matchedDoc.sourceTag;
  }

  let zhSummary = summaryParts.join("；");
  if (!zhSummary) {
    if (matchedDoc) {
      zhSummary = matchedDoc.zh;
    } else if (/Kleppmann/i.test(trimmed)) {
      zhSummary = "《数据密集型应用系统设计（DDIA）》关于数据模式演化与前后向兼容性的工程原则。";
    } else if (/Fowler|Sadalage/i.test(trimmed)) {
      zhSummary = "《演进式数据库设计》Expand-Contract 渐进迁移模式，避免破坏性 DDL 直接中断线上服务。";
    } else if (/SmartBear|Cisco/i.test(trimmed)) {
      zhSummary = "行业代码评审实证研究，指出单次变更规模过大时人工缺陷检出率会显著下降。";
    } else if (/Koc et al\./i.test(trimmed)) {
      zhSummary = "REST API 破坏性变更分类体系研究，用于界定路由与参数修改的兼容性影响。";
    } else {
      zhSummary = "该规则设计所参考的技术规范或工程约束条目。";
    }
  }

  const catMeta = REFERENCE_CATEGORY_META[category];
  return {
    raw: trimmed,
    category,
    categoryLabel: catMeta.label,
    badgeClass: catMeta.badgeClass,
    sourceTag,
    zhSummary,
    links: dedupeLinks(links),
  };
}

// ---------------------------------------------------------------------------
// Technical metadata enum labels for rule detail folds
// ---------------------------------------------------------------------------

const RISK_NATURE_LABELS: Record<string, string> = {
  pr_intrinsic: "变更内生风险 (pr_intrinsic)",
  external_impact: "外部契约与运行影响 (external_impact)",
  pr_intrinsic_risk: "变更内生风险 (pr_intrinsic_risk)",
};

const DEPENDENCY_LEVEL_LABELS: Record<string, string> = {
  language: "语言级 (language)",
  framework: "框架级 (framework)",
  database: "数据与持久层 (database)",
  process: "协作流程级 (process)",
};

const TARGET_LAYER_LABELS: Record<string, string> = {
  ast_syntax: "AST 语法层",
  diff_delta: "Diff 变更增量层",
  call_graph: "调用图层",
  change_metadata: "变更元数据层",
};

const EVIDENCE_TYPE_LABELS: Record<string, string> = {
  code_slice: "源码片段切片",
  symbol_pair: "符号新旧对比",
  metric_value: "度量指标值",
};

const VALIDATION_LEVEL_LABELS: Record<string, string> = {
  literature_inherited: "文献与规范继承 (literature_inherited)",
  empirical_required: "需真实仓库实证验证 (empirical_required)",
  implementation_only: "实现级基准检验 (implementation_only)",
};

export function riskNatureLabel(value?: string | null): string {
  if (!value) return "";
  return RISK_NATURE_LABELS[value] ?? value;
}

export function dependencyLevelLabel(value?: string | null): string {
  if (!value) return "";
  return DEPENDENCY_LEVEL_LABELS[value] ?? value;
}

export function targetLayerLabels(values?: string[] | null): string {
  if (!values?.length) return "";
  return values.map((v) => TARGET_LAYER_LABELS[v] ?? v).join("、");
}

export function evidenceTypeLabels(values?: string[] | null, fallback?: string | null): string {
  if (values?.length) return values.map((v) => EVIDENCE_TYPE_LABELS[v] ?? v).join("、");
  if (!fallback) return "";
  return EVIDENCE_TYPE_LABELS[fallback] ?? fallback;
}

export function validationLevelLabel(value?: string | null): string {
  if (!value) return "";
  return VALIDATION_LEVEL_LABELS[value] ?? value;
}
